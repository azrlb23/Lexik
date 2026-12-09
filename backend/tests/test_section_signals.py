"""Tes sinyal baris untuk pendeteksi bagian."""
from __future__ import annotations

import pytest

from app.engine.section_lines import LineRecord
from app.engine.section_signals import (
    heading_evidence,
    is_figure_caption,
    is_table_caption,
    is_toc_entry,
    looks_like_reference,
)


def _rec(text, size=None, bold=None, table=False, blank=True):
    return LineRecord(0, len(text), text, size, bold, table, None, blank)


@pytest.mark.parametrize("text", [
    "BAB I PENDAHULUAN ........ 1",
    "1.1 Latar Belakang 3",
    "Daftar Isi ii",
    "BAB II TINJAUAN PUSTAKA 5",
    "Tabel 2.1 Perbandingan waktu layanan ......... 7",
    "Chapter 2 Literature Review … 12",
])
def test_is_toc_entry_true(text):
    assert is_toc_entry(text)


@pytest.mark.parametrize("text", [
    "BAB I PENDAHULUAN",
    "LAMPIRAN 1",
    "Appendix 2",
    "Tabel 2.1",
    "Jumlah responden dalam penelitian ini adalah sebanyak 30 orang. Data diambil 2",
    "Penelitian ini dilakukan pada tahun 2020",
])
def test_is_toc_entry_false(text):
    assert not is_toc_entry(text)


@pytest.mark.parametrize("text", [
    "Tabel 2.1 Hasil uji", "Table 3. Results", "Tabel 4.2: Distribusi responden",
    "TABEL 1 Data Sampel",
])
def test_is_table_caption_true(text):
    assert is_table_caption(text)


@pytest.mark.parametrize("text", [
    "Tabel 2.1 menunjukkan bahwa nilai rata-rata meningkat.",
    "Tabel 2.1 di bawah ini memperlihatkan hasil uji.",
    "Table 3 shows that the mean increased.",
    "Tabel 4.1 Hasil uji validitas menunjukkan bahwa semua butir valid.",
    "Layanan | Lama | Baru",
    "Gambar 2.1 Kerangka berpikir",
])
def test_is_table_caption_false(text):
    assert not is_table_caption(text)


def test_is_figure_caption():
    assert is_figure_caption("Gambar 3.1 Diagram alir penelitian")
    assert is_figure_caption("Figure 2. Research framework")
    assert not is_figure_caption("Gambar 3.1 menunjukkan alur penelitian yang dipakai.")
    assert not is_figure_caption("Tabel 2.1 Hasil uji")


@pytest.mark.parametrize("text", [
    "Smith, J. (2020). Judul artikel. Jurnal, 3(2), 1-10.",
    "Wijaya, A. (2020). Sistem Informasi Akademik. Jakarta: Penerbit Contoh.",
    "Santoso, B., & Putri, C. D. (2019). Layanan kampus. Bandung: Pustaka.",
    "[1] A. Kumar, \"Deep learning for text,\" IEEE Access, vol. 8, 2020.",
])
def test_looks_like_reference_true(text):
    assert looks_like_reference(text)


@pytest.mark.parametrize("text", [
    "Menurut Smith (2020), sistem informasi membantu layanan.",
    "Sistem informasi adalah kumpulan komponen yang mengolah data.",
    "Hasil ini sejalan dengan penelitian sebelumnya (Wijaya, 2020).",
])
def test_looks_like_reference_false(text):
    assert not looks_like_reference(text)


def test_heading_evidence_format_signals():
    assert heading_evidence(_rec("BAB I PENDAHULUAN", 16.0, True), 12.0) >= 0.5
    assert heading_evidence(_rec("Pendahuluan", 12.0, True), 12.0) >= 0.5
    assert heading_evidence(_rec("Hasil", 12.0, False), 12.0) < 0.5
    assert heading_evidence(_rec("HASIL", 12.0, False), 12.0) < 0.5


def test_heading_evidence_plain_text_needs_standalone_line():
    assert heading_evidence(_rec("ABSTRAK"), None) >= 0.5
    assert heading_evidence(_rec("Hasil", blank=False), None) < 0.5


def test_heading_evidence_table_row_is_zero():
    assert heading_evidence(_rec("HASIL", 16.0, True, table=True), 12.0) == 0.0
