"""Tes penjaga penolakan: kutipan naratif, baris terbungkus sesudah keterangan, bagian akhir."""
from __future__ import annotations

import pytest

from app.engine.section_detector import detect_sections, label_at
from app.engine.section_lines import LineRecord, StructuredText
from app.engine.section_signals import looks_like_reference
from app.engine.section_types import REFUSED, match_heading
from app.engine.section_types import SectionType as S

B, H = 12.0, 14.0
P = "Penelitian ini dilakukan untuk mengetahui pengaruh variabel terhadap kinerja pegawai."
CITES = [
    "Hal ini sejalan dengan Smith et al. (2020) yang menyatakan bahwa motivasi berpengaruh.",
    "Penelitian Kurniawan et al. (2018) juga menemukan hasil yang sama di Jawa Barat.",
    "Hasil ini konsisten dengan Lee et al. (2019) pada sektor publik di Korea Selatan.",
]
REFS = [
    ("Smith, J. (2020). Judul artikel. Jurnal, 3(2), 1-10.", B, False, 9, True),
    ("Budi, A. (2019). Buku teks. Jakarta: Penerbit.", B, False, 9, True),
]


def _doc(rows) -> dict[str, tuple[S, float]]:
    """rows: (teks, ukuran, tebal, halaman, baris_kosong_sebelum)."""
    text, recs, off = "", [], 0
    for teks, size, bold, page, blank in rows:
        if blank and recs:
            text, off = text + "\n", off + 1
        recs.append(LineRecord(off, off + len(teks), teks, size, bold, False, page, blank or not recs))
        text, off = text + teks + "\n", off + len(teks) + 1
    smap = detect_sections(StructuredText(text, recs))
    return {r.text: label_at(smap, r.start) for r in recs}


@pytest.mark.parametrize("text", [
    *CITES,
    "Menurut Rahman, (2019) kinerja dipengaruhi oleh banyak faktor eksternal.",
    "Temuan ini didukung oleh Budi dan Sari (2021), yang meneliti hal serupa.",
    "Selain itu, Wijaya (2020) menunjukkan bahwa beban kerja memengaruhi stres.",
    "Pada tahun 2020, pemerintah mengeluarkan kebijakan baru tentang pendidikan.",
    "Badan Pusat Statistik (2021) mencatat kenaikan jumlah mahasiswa.",
])
def test_narrative_citation_is_not_reference(text):
    assert not looks_like_reference(text)


@pytest.mark.parametrize("text", [
    "Sugiyono. (2019). Metode Penelitian Kuantitatif. Bandung: Alfabeta.",
    "Badan Pusat Statistik. (2021). Statistik Pendidikan. Jakarta: BPS.",
    "Smith, J., & Lee, K. (2020). Title of work. Journal, 2(1), 3-9.",
    "Smith, J. 2020. Campus systems. Journal of Education 3: 1-10.",
])
def test_reference_entries_still_recognised(text):
    assert looks_like_reference(text)


def test_citation_sentences_in_chapter_stay_in_chapter():
    rows = [("BAB IV HASIL DAN PEMBAHASAN", H, True, 1, True), (P, B, False, 1, True)]
    labels = _doc(rows + [(c, B, False, 1, True) for c in CITES])
    assert all(labels[c][0] == S.HASIL_PEMBAHASAN for c in CITES)
    plain = _doc([(P, None, None, None, True)] + [(c, None, None, None, True) for c in CITES])
    assert all(plain[c][0] == S.UMUM for c in CITES)


def test_wrapped_body_after_caption_is_not_table():
    body = ["Berdasarkan hasil pengujian yang telah", "dilakukan, seluruh butir pertanyaan pada",
            "kuesioner dinyatakan valid karena nilai r", "hitung lebih besar dari r tabel pada",
            "taraf signifikansi lima persen."]
    labels = _doc([("BAB IV HASIL DAN PEMBAHASAN", 12.0, True, 4, True),
                   ("Tabel 4.1 Hasil Uji Validitas", 10.0, False, 4, True)]
                  + [(t, 10.0, False, 4, i == 0) for i, t in enumerate(body)])
    assert labels["Tabel 4.1 Hasil Uji Validitas"][0] == S.TABEL_KETERANGAN
    assert all(labels[t][0] == S.HASIL_PEMBAHASAN for t in body)


@pytest.mark.parametrize("text", [
    "Lampiran 1. Kuesioner Penelitian", "Lampiran 1 Kuesioner Penelitian",
    "LAMPIRAN 2: TRANSKRIP WAWANCARA", "Appendix A: Questionnaire Items",
])
def test_titled_appendix_heading_matches(text):
    assert match_heading(text) == S.LAMPIRAN


def test_appendix_pattern_rejects_sentence():
    assert match_heading("Lampiran 1 berisi kuesioner yang dipakai") is None


def _after_refs(head: tuple, prose: str) -> dict[str, tuple[S, float]]:
    return _doc([("BAB I PENDAHULUAN", H, True, 5, True), (P, B, False, 5, True),
                 ("DAFTAR PUSTAKA", H, True, 9, True), *REFS, head, (prose, B, False, 10, True)])


@pytest.mark.parametrize("head", [
    ("Lampiran 1. Kuesioner Penelitian", H, True, 10, True),
    ("Lampiran 1 Kuesioner Penelitian", H, True, 10, True),
])
def test_titled_appendix_closes_references(head):
    prose = "Kuesioner ini disusun untuk mengukur kepuasan pengguna layanan."
    labels = _after_refs(head, prose)
    assert labels[REFS[0][0]][0] == S.DAFTAR_PUSTAKA
    assert labels[head[0]][0] == S.JUDUL_BAGIAN
    assert labels[prose] == (S.LAMPIRAN, 1.0)


@pytest.mark.parametrize("head", [
    ("Biodata Penulis", H, True, 10, True),
    ("DAFTAR RIWAYAT HIDUP", B, False, 10, True),
    ("PERNYATAAN KEASLIAN SKRIPSI", H, True, 10, True),
])
def test_back_matter_heading_closes_references(head):
    prose = "Penulis lahir di Bandung pada tahun 2000 dan bersekolah di kota yang sama."
    labels = _after_refs(head, prose)
    assert labels[REFS[1][0]][0] == S.DAFTAR_PUSTAKA
    assert labels[prose][0] not in REFUSED


def test_reference_group_heading_keeps_references():
    labels = _doc([("DAFTAR PUSTAKA", H, True, 9, True), ("Buku", B, True, 9, True), *REFS])
    assert labels[REFS[1][0]][0] == S.DAFTAR_PUSTAKA
