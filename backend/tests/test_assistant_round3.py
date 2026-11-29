import uuid

from app.core.config import settings
from app.services.chat_cited_context import is_summary_request, stratified_indices, used_citations
from app.services.chat_highlights import build_highlight_answer, is_highlight_request
from app.services.chat_prompt import _TASK_INSTRUCTIONS, build_prompt
from app.services.chat_references import extract_reference_lines, remove_reference_line
from app.services.paraphrase_prompt import build_paraphrase_prompt, score_paraphrase_variations


def test_highlight_intent_detection():
    for q in ("coba tampilkan bagian yang di highlight", "Jelaskan arti warna merah", "mana yang disorot?", "kalimat apa saja yang ditandai"):
        assert is_highlight_request(q), q
    for q in ("ringkas naskah saya", "perbaiki kalimat ini", "apa itu plagiarisme"):
        assert not is_highlight_request(q), q


def _anno(color, text, sim=0.0, sid=None, reason="", source=""):
    return {"color": color, "text_snippet": text, "similarity": sim, "sentence_id": sid, "reason": reason, "source_title": source}


def test_highlight_listing_groups_by_color_with_clickable_citations():
    sid1, sid2 = str(uuid.uuid4()), str(uuid.uuid4())
    annos = [_anno("ORANGE", "Kalimat makna sama.", 0.8, sid2, "Parafrasa semantik", "Sumber B"),
             _anno("RED", "Kalimat kata sama.", 0.95, sid1, "Kecocokan leksikal", "Sumber A"),
             _anno("YELLOW", "Kalimat pola AI.", 0.7, None, "Pola AI")]
    text, cites = build_highlight_answer("Skripsi.docx", uuid.uuid4(), annos)
    assert "Merah: kata sama" in text and "Oranye: makna sama" in text and "Kuning" in text
    assert text.index("[H1]") < text.index("[H2]")          # merah lebih dulu
    assert [c["key"] for c in cites] == ["H1", "H2", "H3"] and cites[0]["sentence_id"] == sid1 and cites[2]["sentence_id"] is None


def test_highlight_listing_caps_long_groups_and_handles_empty():
    many = [_anno("RED", f"Kalimat nomor {i} cukup panjang.", 0.9 - i / 1000, str(uuid.uuid4())) for i in range(40)]
    text, cites = build_highlight_answer("A", uuid.uuid4(), many)
    assert len(cites) == 25 and "dan 15 kalimat lain" in text
    empty_text, empty_cites = build_highlight_answer("A", uuid.uuid4(), [])
    assert "belum memiliki bagian yang disorot" in empty_text and empty_cites == []


def test_used_citations_keep_only_referenced_markers():
    cites = [{"key": f"S{i}", "excerpt": "x"} for i in range(1, 5)]
    assert [c["key"] for c in used_citations("Menurut [S2] dan [S4], tetapi [S9] tidak ada.", cites)] == ["S2", "S4"]


def test_summary_requests_use_even_sampling():
    assert is_summary_request("Tolong ringkas naskah ini") and not is_summary_request("apa metodenya?")
    idx = stratified_indices(100, 24)
    assert len(idx) == 24 and idx[0] == 0 and idx[-1] >= 90
    assert stratified_indices(5, 24) == [0, 1, 2, 3, 4]


def test_reference_lines_detected_and_removable():
    ans = ("Berikut rujukannya:\n1. Penulis Fiktif, B. (2021). Teori pembelajaran adaptif berbasis kuantum untuk sekolah dasar. Jurnal X.\n"
           "- Doe, J. (2020). Sebuah judul yang cukup panjang. doi:10.1234/abcd.5678\nCatatan tanpa tahun.")
    lines = extract_reference_lines(ans)
    assert len(lines) == 2
    cleaned = remove_reference_line(ans, lines[0][0])
    assert "Fiktif" not in cleaned and "Doe, J." in cleaned


def test_paraphrase_variations_flag_and_sort_source_copies():
    source = "Kenaikan harga bahan bakar minyak menyebabkan inflasi naik tajam pada triwulan akhir tahun ini."
    variations = [
        {"option_id": 1, "style": "Formal", "text": "Kenaikan harga bahan bakar minyak menyebabkan inflasi naik tajam pada triwulan akhir tahun ini."},
        {"option_id": 2, "style": "Ringkas", "text": "Melonjaknya biaya energi mendorong laju inflasi meningkat drastis sepanjang kuartal penutup periode berjalan."},
    ]
    scored = score_paraphrase_variations("Kalimat asli yang lain sekali.", variations, [source])
    assert scored[0]["option_id"] == 2 and scored[0]["similar_to_source"] is False
    assert scored[1]["similar_to_source"] is True and scored[1]["source_overlap_pct"] >= 50
    assert score_paraphrase_variations("x", variations)[0]["similar_to_source"] is False
    assert "naskah_asal" in build_paraphrase_prompt("teks", "SENTENCE", [source]) and "naskah_asal" not in build_paraphrase_prompt("teks", "SENTENCE")


def test_style_mode_is_advice_not_official_spelling_check():
    text = _TASK_INSTRUCTIONS["EYD_PROOFREAD"]
    assert "SARAN" in text and "bukan vonis ejaan resmi" in text
    assert "[S1]" in build_prompt("tanya", "ctx", [])


def test_output_limit_is_explicit_and_generous():
    assert settings.LLM_MAX_OUTPUT_TOKENS >= 4000
