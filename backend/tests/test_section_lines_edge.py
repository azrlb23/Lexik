"""Kasus tepi: baris tak cocok tidak ditebak, PDF tanpa teks, DOCX hanya tabel, berkas kosong."""
from __future__ import annotations

import docx
from reportlab.pdfgen import canvas

from app.engine.file_text_extractor import extract_structured_text
from app.engine.pdf_line_records import _align_page


def test_unmatched_line_keeps_size_and_bold_none():
    word_lines = [("barisada", 12.0, False, False)]
    feats = _align_page("baris ada\nbaris hilang", word_lines, 1)
    assert (feats[0].size, feats[0].bold) == (12.0, False)
    assert (feats[1].size, feats[1].bold) == (None, None)
    assert feats[1].page == 1


def test_duplicate_text_is_matched_in_order():
    word_lines = [("ulang", 10.0, False, False), ("ulang", 18.0, True, False)]
    feats = _align_page("ulang\nulang", word_lines, 1)
    assert [f.size for f in feats] == [10.0, 18.0]
    assert [f.bold for f in feats] == [False, True]


def test_in_table_flag_and_pipe_rows():
    word_lines = [("ab", 11.0, False, True)]
    feats = _align_page("a b\nx | y", word_lines, 2)
    assert feats[0].is_table_row is True
    assert feats[1].is_table_row is True and feats[1].size is None


def test_pdf_without_text_layer_uses_fallback(tmp_path):
    path = str(tmp_path / "kosong.pdf")
    c = canvas.Canvas(path)
    c.showPage()
    c.save()
    result = extract_structured_text(path)
    assert result.text.startswith("%PDF")
    assert all(r.size is None for r in result.lines)


def test_docx_with_only_tables(tmp_path):
    path = str(tmp_path / "tabel.docx")
    doc = docx.Document()
    table = doc.add_table(rows=2, cols=2)
    for i, row in enumerate((("a", "b"), ("c", "d"))):
        for j, teks in enumerate(row):
            table.cell(i, j).text = teks
    doc.save(path)
    result = extract_structured_text(path)
    assert result.text == "a | b\n\nc | d"
    assert all(r.is_table_row for r in result.lines)


def test_empty_file_gives_no_records(tmp_path):
    path = str(tmp_path / "kosong.txt")
    open(path, "w").close()
    result = extract_structured_text(path)
    assert result.text == "" and result.lines == []


def test_ground_truth_labels_all_headings_as_judul_bagian(tmp_path):
    from app.engine.section_types import SectionType
    from tests.section_fixtures import build_thesis_docx

    truth = build_thesis_docx(str(tmp_path / "t.docx"))
    for judul in ("BAB I PENDAHULUAN", "ABSTRAK", "DAFTAR ISI", "1.1 Latar Belakang"):
        assert truth[judul] is SectionType.JUDUL_BAGIAN
    assert truth["Registrasi | 30 menit | 5 menit"] is SectionType.TABEL_ISI
    assert truth["Bab I Pendahuluan .................................. 1"] is SectionType.DAFTAR_ISI
