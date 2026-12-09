"""Tes catatan baris terstruktur: teks identik dengan ekstraksi lama, offset, sinyal format."""
from __future__ import annotations

import os
from statistics import median

import pytest

from app.engine.file_text_extractor import extract_structured_text, extract_text_from_file
from tests.section_fixtures import (
    build_english_thesis_docx,
    build_plain_text,
    build_thesis_docx,
    build_thesis_pdf,
)

_GOLDEN = os.path.join(os.path.dirname(__file__), "golden_text")


def _golden(name: str) -> str:
    with open(os.path.join(_GOLDEN, name), encoding="utf-8") as f:
        return f.read()


@pytest.fixture
def docx_path(tmp_path):
    path = str(tmp_path / "skripsi.docx")
    build_thesis_docx(path)
    return path


@pytest.fixture
def pdf_path(tmp_path):
    path = str(tmp_path / "skripsi.pdf")
    build_thesis_pdf(path)
    return path


def _body_median(records) -> float:
    return median(r.size for r in records if r.size is not None and not r.text.isupper())


def test_docx_text_identical_to_legacy_extraction(docx_path):
    assert extract_structured_text(docx_path).text == _golden("thesis_docx.txt")
    assert extract_text_from_file(docx_path) == _golden("thesis_docx.txt")


def test_pdf_text_identical_to_legacy_extraction(pdf_path):
    assert extract_structured_text(pdf_path).text == _golden("thesis_pdf.txt")
    assert extract_text_from_file(pdf_path) == _golden("thesis_pdf.txt")


def test_docx_records_carry_style_and_table_flags(docx_path):
    records = extract_structured_text(docx_path).lines
    by_text = {r.text: r for r in records}
    heading = by_text["BAB I PENDAHULUAN"]
    assert heading.bold is True
    assert heading.size > _body_median(records)
    assert by_text["Sistem informasi adalah kumpulan komponen yang mengolah data."].bold is False
    row = by_text["Registrasi | 30 menit | 5 menit"]
    assert row.is_table_row is True
    assert not by_text["Tabel 2.1 menunjukkan perbandingan waktu layanan."].is_table_row


def test_pdf_records_have_font_size(pdf_path):
    records = extract_structured_text(pdf_path).lines
    by_text = {r.text: r for r in records}
    heading = by_text["BAB I PENDAHULUAN"]
    assert heading.bold is True
    assert heading.size > _body_median(records)
    assert heading.page is not None


def test_pdf_ruled_table_rows_are_flagged(pdf_path):
    by_text = {r.text: r for r in extract_structured_text(pdf_path).lines}
    assert by_text["Registrasi 30 menit 5 menit"].is_table_row is True
    assert by_text["Layanan Lama Baru"].is_table_row is True
    assert by_text["Tabel 2.1 menunjukkan perbandingan waktu layanan."].is_table_row is False


def test_pdf_alignment_matches_every_line_of_fixture(pdf_path):
    records = extract_structured_text(pdf_path).lines
    assert [r.text for r in records if r.size is None] == []


@pytest.mark.parametrize("kind", ["docx", "pdf", "txt"])
def test_offsets_point_into_text(tmp_path, kind):
    path = str(tmp_path / f"naskah.{kind}")
    {"docx": build_thesis_docx, "pdf": build_thesis_pdf, "txt": build_plain_text}[kind](path)
    result = extract_structured_text(path)
    for r in result.lines:
        assert result.text[r.start:r.end].strip() == r.text.strip()
    expected = [ln.strip() for ln in result.text.split("\n") if ln.strip()]
    assert [r.text for r in result.lines] == expected
    assert [r.start for r in result.lines] == sorted(r.start for r in result.lines)


def test_blank_before_marks_paragraph_starts(pdf_path):
    records = extract_structured_text(pdf_path).lines
    assert records[0].blank_before is True
    assert records[1].blank_before is False
    pengesahan = next(r for r in records if r.text == "LEMBAR PENGESAHAN")
    assert pengesahan.blank_before is True


def test_plain_text_records_have_no_font_info(tmp_path):
    path = str(tmp_path / "naskah.txt")
    build_plain_text(path)
    records = extract_structured_text(path).lines
    assert records
    assert all(r.size is None and r.bold is None and not r.is_table_row for r in records)


def test_english_docx_fixture_extracts(tmp_path):
    path = str(tmp_path / "thesis.docx")
    truth = build_english_thesis_docx(path)
    texts = {r.text for r in extract_structured_text(path).lines}
    assert texts == set(truth)


def test_ground_truth_covers_every_pdf_and_docx_line(tmp_path):
    for builder, ext in ((build_thesis_docx, "docx"), (build_thesis_pdf, "pdf")):
        path = str(tmp_path / f"t.{ext}")
        truth = builder(path)
        assert {r.text for r in extract_structured_text(path).lines} == set(truth)
