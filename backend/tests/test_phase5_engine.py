from __future__ import annotations

from app.engine.bibliography_parser import find_bibliography_section, parse_bibliography_with_meta
from app.engine.citation_verifier import CitationFinding, merge_citation_annotations
from app.engine.preprocessor import TextPreprocessor
from app.engine.tier1_lexical import WinnowingLexicalEngine
from app.engine.tier3_calibration import calibrated_burstiness_factor
from app.engine.tier3_stylometric import StylometricEngine
from app.engine.tier4_weights import normalize_weights


def test_m10_short_text_under_5_sentences_returns_zero_t3_and_human_burstiness_calibrated():
    short_txt = "Kalimat pertama yang cukup panjang. Kalimat kedua juga cukup jelas."
    spans = TextPreprocessor().segment_sentences(short_txt)
    res = StylometricEngine().analyze_document(short_txt, spans)
    assert res.score_t3 == 0.0
    assert res.is_ai_monotonous is False
    assert calibrated_burstiness_factor(0.18, 0.20) < 0.15


def test_m12_bibliography_skips_toc_handles_institutions_and_unverified_no_ai_flag():
    doc = (
        "Daftar Isi\nDaftar Pustaka ........ 45\n\n"
        "BAB I Pendahuluan\nTeks isi.\n\n"
        "Daftar Pustaka\n"
        "Kementerian Pendidikan. (2024). Pedoman Penulisan Ilmiah Nasional.\n"
        "van der Berg, J. (2022). Academic Integrity in Digital Era.\n"
        "Smith J. (2020). Citation Patterns in Computer Science.\n"
    )
    sec = find_bibliography_section(doc)
    assert sec is not None and "Kementerian Pendidikan" in sec[1]
    entries, total, truncated = parse_bibliography_with_meta(doc, max_entries=2)
    assert total == 3 and truncated is True and len(entries) == 2

    finding = CitationFinding(
        raw_text="Smith J. (2020).", start_char=0, end_char=16, doi=None,
        status="UNVERIFIED", reason="Tidak ditemukan", confidence_score=0.85,
    )
    merged = merge_citation_annotations([], [finding])
    assert merged[0]["ai_flag"] is False


def test_m13_lexical_skips_missing_doc_id():
    eng = WinnowingLexicalEngine()
    txt = "Implementasi algoritma winnowing pada deteksi plagiarisme naskah akademik modern."
    spans = TextPreprocessor().segment_sentences(txt)
    fps = eng.extract_fingerprints(txt)
    bad_index = {h: [{"title": "Tanpa ID", "snippet": txt}] for h, _ in fps}
    res = eng.analyze_document(txt, spans, bad_index)
    assert res.sentence_matches == []
    assert res.score_t1 == 0.0


def test_l12_normalize_weights_sums_to_one():
    wl, ws, wt = normalize_weights(2.0, 2.0, 1.0)
    assert abs((wl + ws + wt) - 1.0) < 1e-6


def test_m10_5_plus_monotonic_ai_sentences_detected():
    ai_txt = " ".join([
        "Sistem kecerdasan buatan memainkan peran sangat penting dalam perkembangan teknologi informasi modern saat ini.",
        "Penggunaan model pembelajaran mesin memberikan dampak signifikan terhadap efisiensi analisis data berskala besar di kampus.",
        "Secara keseluruhan dapat disimpulkan bahwa implementasi platform digital membawa banyak kemudahan bagi seluruh mahasiswa aktif.",
        "Penting untuk dicatat bahwa tata kelola teknologi informasi membutuhkan komitmen berkelanjutan dari setiap pemangku kepentingan.",
        "Selain itu pengembangan sistem akademik berbasis kecerdasan buatan menuntut evaluasi berkala terhadap kualitas hasil deteksi.",
    ])
    spans = TextPreprocessor().segment_sentences(ai_txt)
    res = StylometricEngine().analyze_document(ai_txt, spans)
    assert res.is_ai_monotonous is True
    assert res.score_t3 >= 35.0
