"""Tes kasus sulit pendeteksi bagian: tanpa judul, Inggris, sampul, daftar isi, jebakan."""
from __future__ import annotations

from app.engine.file_text_extractor import extract_structured_text
from app.engine.section_detector import detect_sections, label_at
from app.engine.section_lines import LineFeatures, attach_features, plain_structured
from app.engine.section_types import REFUSED
from app.engine.section_types import SectionType as S
from tests.section_fixtures import build_english_thesis_docx, build_plain_text


def _labels(doc) -> dict[str, S]:
    smap = detect_sections(doc)
    return {r.text: label_at(smap, r.start)[0] for r in doc.lines}


def _plain(*paragraphs: str) -> dict[str, S]:
    return _labels(plain_structured("\n\n".join(paragraphs)))


def _docx_like(rows: list[tuple[str, float | None, bool | None, bool]]) -> dict[str, S]:
    """Simulasi DOCX: tiap entri (teks, ukuran, tebal, baris tabel)."""
    teks = "\n\n".join(r[0] for r in rows)
    feats = [LineFeatures(size, bold, tabel) for _, size, bold, tabel in rows]
    return _labels(attach_features(teks, feats))


def test_no_headings_everything_umum(tmp_path):
    path = str(tmp_path / "polos.txt")
    truth = build_plain_text(path)
    labels = _labels(extract_structured_text(path))
    assert set(labels) == set(truth)
    assert set(labels.values()) == {S.UMUM}


def test_english_document(tmp_path):
    path = str(tmp_path / "en.docx")
    truth = build_english_thesis_docx(path)
    labels = _labels(extract_structured_text(path))
    assert labels == {teks: truth[teks] for teks in labels}


def test_body_sentence_with_section_word_is_not_heading():
    labels = _plain(
        "ABSTRAK", "Penelitian ini membahas layanan kampus.",
        "Metode yang dipakai adalah survei daring.", "Hasil penelitian menunjukkan peningkatan.",
    )
    assert labels["Metode yang dipakai adalah survei daring."] == S.ABSTRAK
    assert labels["Hasil penelitian menunjukkan peningkatan."] == S.ABSTRAK


def test_cover_before_first_heading_on_page_one():
    labels = _plain("UNIVERSITAS CONTOH", "SKRIPSI", "Disusun oleh Budi", "ABSTRAK", "Isi abstrak.")
    assert labels["UNIVERSITAS CONTOH"] == S.COVER
    assert labels["Disusun oleh Budi"] == S.COVER
    labels = _plain(
        "Tulisan ini menjelaskan cara kerja layanan akademik kepada pembaca umum.",
        "ABSTRAK", "Isi abstrak.",
    )
    assert labels["Tulisan ini menjelaskan cara kerja layanan akademik kepada pembaca umum."] == S.UMUM


def test_toc_does_not_open_new_chapters():
    labels = _plain(
        "DAFTAR ISI", "BAB I PENDAHULUAN 1", "BAB II TINJAUAN PUSTAKA 5", "DAFTAR PUSTAKA 20",
        "BAB I PENDAHULUAN", "Kampus memakai sistem baru.",
    )
    assert labels["BAB II TINJAUAN PUSTAKA 5"] == S.DAFTAR_ISI
    assert labels["DAFTAR PUSTAKA 20"] == S.DAFTAR_ISI
    assert labels["BAB I PENDAHULUAN"] == S.JUDUL_BAGIAN
    assert labels["Kampus memakai sistem baru."] == S.PENDAHULUAN


def test_toc_without_page_numbers_repeating_chapter_titles():
    labels = _plain(
        "DAFTAR ISI", "BAB I PENDAHULUAN", "BAB II TINJAUAN PUSTAKA",
        "BAB I PENDAHULUAN", "Kampus memakai sistem baru.",
        "BAB II TINJAUAN PUSTAKA", "Teori sistem informasi dibahas di sini.",
    )
    assert labels["Kampus memakai sistem baru."] == S.PENDAHULUAN
    assert labels["Teori sistem informasi dibahas di sini."] == S.TINJAUAN_PUSTAKA


def test_numbered_metode_subheading_does_not_open_metode():
    labels = _plain(
        "BAB II TINJAUAN PUSTAKA", "2.1 Metode",
        "Metode pembelajaran adalah cara guru mengajar di kelas.",
    )
    assert labels["2.1 Metode"] == S.JUDUL_BAGIAN
    assert labels["Metode pembelajaran adalah cara guru mengajar di kelas."] == S.TINJAUAN_PUSTAKA


def test_one_word_heading_word_in_running_text():
    labels = _docx_like([
        ("ABSTRAK", 16.0, True, False), ("Penelitian ini membahas layanan.", 12.0, False, False),
        ("Hasil", 12.0, False, False), ("Results", 12.0, None, False),
        ("Survei diikuti seratus mahasiswa.", 12.0, False, False),
    ])
    assert labels["Hasil"] == S.ABSTRAK
    assert labels["Results"] == S.ABSTRAK
    plain = _labels(plain_structured("ABSTRAK\n\nPenelitian ini membahas\nHasil\nyang dicapai."))
    assert plain["Hasil"] == S.ABSTRAK


def test_table_row_that_looks_like_heading_is_never_heading():
    labels = _docx_like([
        ("BAB IV HASIL DAN PEMBAHASAN", 16.0, True, False),
        ("Responden menilai sistem cepat.", 12.0, False, False),
        ("DAFTAR PUSTAKA", None, None, True), ("Hasil | 80", None, None, True),
        ("Nilai rata-rata naik setelah sistem dipakai.", 12.0, False, False),
    ])
    assert labels["DAFTAR PUSTAKA"] == S.TABEL_ISI
    assert labels["Nilai rata-rata naik setelah sistem dipakai."] == S.HASIL_PEMBAHASAN


def test_body_lines_never_refused_in_plain_thesis():
    labels = _plain(
        "BAB III METODE PENELITIAN", "Penelitian ini memakai survei.",
        "Tabel 3.1 menunjukkan jumlah sampel tiap fakultas.", "Gambar 3.1 Diagram alir",
        "Bab ini menjelaskan langkah penelitian secara rinci.",
    )
    for teks in ("Penelitian ini memakai survei.", "Tabel 3.1 menunjukkan jumlah sampel tiap fakultas.",
                 "Bab ini menjelaskan langkah penelitian secara rinci."):
        assert labels[teks] not in REFUSED
        assert labels[teks] == S.METODE
    assert labels["Gambar 3.1 Diagram alir"] == S.GAMBAR_KETERANGAN
