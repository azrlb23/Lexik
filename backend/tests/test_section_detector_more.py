"""Tes tambahan pendeteksi bagian: artikel jurnal, jebakan judul tebal, penutupan daftar isi."""
from __future__ import annotations

from app.engine.section_detector import detect_sections, label_at
from app.engine.section_lines import LineFeatures, attach_features, plain_structured
from app.engine.section_types import SectionType as S


def _labels(doc) -> dict[str, S]:
    smap = detect_sections(doc)
    return {r.text: label_at(smap, r.start)[0] for r in doc.lines}


def _docx_like(rows: list[tuple[str, float | None, bool | None]]) -> dict[str, S]:
    teks = "\n\n".join(r[0] for r in rows)
    return _labels(attach_features(teks, [LineFeatures(s, b) for _, s, b in rows]))


def test_journal_article_without_chapters():
    labels = _labels(plain_structured("\n\n".join([
        "Abstract", "We study campus services with a survey.",
        "1. Introduction", "Campus services are slow.",
        "2. Methods", "2.1 Data", "We surveyed two hundred students.",
        "3. Results and Discussion", "Most students prefer the new system.",
        "4. Conclusion", "The new system is faster.",
        "References", "Smith, J. (2020). Campus systems. Journal, 3(2), 1-10.",
    ])))
    assert labels["We study campus services with a survey."] == S.ABSTRAK
    assert labels["Campus services are slow."] == S.PENDAHULUAN
    assert labels["2.1 Data"] == S.JUDUL_BAGIAN
    assert labels["We surveyed two hundred students."] == S.METODE
    assert labels["Most students prefer the new system."] == S.HASIL_PEMBAHASAN
    assert labels["The new system is faster."] == S.KESIMPULAN
    assert labels["Smith, J. (2020). Campus systems. Journal, 3(2), 1-10."] == S.DAFTAR_PUSTAKA


def test_bold_term_line_in_body_is_not_heading():
    labels = _docx_like([
        ("BAB II TINJAUAN PUSTAKA", 16.0, True), ("Teori sistem dijelaskan berikut.", 12.0, False),
        ("Login: pengguna masuk ke sistem", 12.0, True), ("Sistem memeriksa sandi.", 12.0, False),
    ])
    assert labels["Login: pengguna masuk ke sistem"] == S.TINJAUAN_PUSTAKA


def test_front_matter_word_inside_chapter_does_not_open_section():
    labels = _docx_like([
        ("BAB V PENUTUP", 16.0, True), ("Ringkasan", 12.0, True),
        ("Penelitian ini menyimpulkan bahwa sistem baru lebih cepat.", 12.0, False),
    ])
    assert labels["Ringkasan"] == S.JUDUL_BAGIAN
    assert labels["Penelitian ini menyimpulkan bahwa sistem baru lebih cepat."] == S.KESIMPULAN


def test_toc_closed_by_body_sentence_falls_back_to_umum():
    labels = _labels(plain_structured("\n\n".join([
        "DAFTAR ISI", "BAB I PENDAHULUAN 1",
        "Naskah ini kemudian berlanjut dengan uraian tanpa judul yang terbaca.",
    ])))
    assert labels["BAB I PENDAHULUAN 1"] == S.DAFTAR_ISI
    assert labels["Naskah ini kemudian berlanjut dengan uraian tanpa judul yang terbaca."] == S.UMUM


def test_references_without_heading_are_detected_at_end():
    refs = [
        "Smith, J. (2020). Campus systems. Journal, 3(2), 1-10.",
        "Wijaya, A. (2018). Sistem Layanan. Jakarta: Contoh.",
        "Putri, C. D. (2019). Layanan Digital. Bandung: Maju.",
    ]
    labels = _labels(plain_structured("\n\n".join([
        "BAB V PENUTUP", "Sistem baru lebih cepat menurut Smith (2020).", *refs,
    ])))
    assert labels["Sistem baru lebih cepat menurut Smith (2020)."] == S.KESIMPULAN
    assert all(labels[r] == S.DAFTAR_PUSTAKA for r in refs)


def test_chapter_heading_ends_reference_section():
    labels = _labels(plain_structured("\n\n".join([
        "DAFTAR PUSTAKA", "Smith, J. (2020). Campus systems. Journal, 3(2), 1-10.",
        "BAB II TINJAUAN PUSTAKA", "Teori sistem dijelaskan di bab ini.",
    ])))
    assert labels["Teori sistem dijelaskan di bab ini."] == S.TINJAUAN_PUSTAKA
    assert labels["DAFTAR PUSTAKA"] == S.JUDUL_BAGIAN


def test_unknown_chapter_title_is_umum_not_guessed():
    labels = _docx_like([
        ("BAB IV ANALISIS DAN PERANCANGAN SISTEM", 16.0, True),
        ("Sistem dirancang dengan diagram alir.", 12.0, False),
        ("BAB V METODE DAN HASIL", 16.0, True), ("Bagian ini memuat dua hal.", 12.0, False),
    ])
    assert labels["Sistem dirancang dengan diagram alir."] == S.UMUM
    assert labels["Bagian ini memuat dua hal."] == S.UMUM


def _pdf_like(rows: list[tuple[str, float, bool]]) -> dict[str, S]:
    """Simulasi PDF: baris berurutan tanpa baris kosong, satu halaman."""
    teks = "\n".join(r[0] for r in rows)
    return _labels(attach_features(teks, [LineFeatures(s, b, False, 1) for _, s, b in rows]))


def test_wrapped_body_after_toc_is_not_refused():
    labels = _pdf_like([
        ("DAFTAR ISI", 16.0, True), ("BAB I PENDAHULUAN ........ 1", 11.0, False),
        ("2.1.1 Sistem informasi akademik berbasis web pada perguruan tinggi", 11.0, False),
        ("swasta di Indonesia ........ 12", 11.0, False),
        ("Penelitian ini membahas layanan akademik di kampus negeri yang", 11.0, False),
        ("masih berjalan secara manual sejak lama sekali.", 11.0, False),
    ])
    assert labels["2.1.1 Sistem informasi akademik berbasis web pada perguruan tinggi"] == S.DAFTAR_ISI
    assert labels["Penelitian ini membahas layanan akademik di kampus negeri yang"] == S.UMUM
    assert labels["masih berjalan secara manual sejak lama sekali."] == S.UMUM


def test_wrapped_body_sentence_starting_with_table_is_not_caption():
    labels = _pdf_like([
        ("BAB IV HASIL DAN PEMBAHASAN", 16.0, True),
        ("Tabel 4.1 Hasil uji normalitas data penelitian pada kelompok", 11.0, False),
        ("kontrol menunjukkan bahwa data berdistribusi normal.", 11.0, False),
        ("Tabel 4.2 Hasil uji homogenitas", 11.0, False),
        ("Kelompok | Nilai", 11.0, False),
    ])
    assert labels["Tabel 4.1 Hasil uji normalitas data penelitian pada kelompok"] == S.HASIL_PEMBAHASAN
    assert labels["Tabel 4.2 Hasil uji homogenitas"] == S.TABEL_KETERANGAN


def test_unmatched_caps_heading_closes_reference_list():
    labels = _docx_like([
        ("DAFTAR PUSTAKA", 16.0, True),
        ("Smith, J. (2020). Campus systems. Journal, 3(2), 1-10.", 12.0, False),
        ("RIWAYAT HIDUP", 16.0, True),
        ("Penulis lahir di Bandung dan menempuh studi di kampus ini.", 12.0, False),
    ])
    assert labels["Smith, J. (2020). Campus systems. Journal, 3(2), 1-10."] == S.DAFTAR_PUSTAKA
    assert labels["Penulis lahir di Bandung dan menempuh studi di kampus ini."] == S.UMUM


def test_cover_only_on_page_one():
    rows = [("UNIVERSITAS CONTOH", 1), ("SKRIPSI", 1),
            ("Halaman ini berisi pernyataan penulis tentang keaslian karya.", 2),
            ("ABSTRAK", 3), ("Penelitian ini membahas layanan kampus.", 3)]
    teks = "\n\n".join(r[0] for r in rows)
    feats = [LineFeatures(16.0 if t == "ABSTRAK" else 11.0, t == "ABSTRAK", False, p)
             for t, p in rows]
    labels = _labels(attach_features(teks, feats))
    assert labels["UNIVERSITAS CONTOH"] == S.COVER
    assert labels["Halaman ini berisi pernyataan penulis tentang keaslian karya."] == S.UMUM
    assert labels["Penelitian ini membahas layanan kampus."] == S.ABSTRAK
