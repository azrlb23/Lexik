from __future__ import annotations

import os
import sys
import uuid
import zipfile
from types import SimpleNamespace
from unittest.mock import patch

import docx
from lxml import etree

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app.engine.file_text_extractor import extract_text_from_file
from app.engine.pdf_text_cleaner import format_pdf_page_with_tables, strip_repeated_headers_footers
from app.engine.tier1_filters import is_heading_or_too_short
from app.services.document_html_extractor import extract_initial_document_html

_W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"


def _build_complex_docx(path) -> None:
    doc = docx.Document()
    p_box = doc.add_paragraph()
    txbx_xml = (
        f'<w:drawing xmlns:w="{_W_NS}">'
        f'<w:txbxContent><w:p><w:r><w:t>Isi Kotak Diagram Penting</w:t></w:r></w:p></w:txbxContent>'
        f"</w:drawing>"
    )
    p_box._p.append(etree.fromstring(txbx_xml))

    p_math = doc.add_paragraph("Persamaan energi: ")
    math_xml = f'<m:oMath xmlns:m="{_M_NS}"><m:r><m:t>E=mc2</m:t></m:r></m:oMath>'
    p_math._p.append(etree.fromstring(math_xml))
    doc.save(path)

    footnotes_xml = (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:footnotes xmlns:w="{_W_NS}">'
        f'<w:footnote w:type="separator" w:id="-1"><w:p><w:r><w:t>---SEP---</w:t></w:r></w:p></w:footnote>'
        f'<w:footnote w:id="1"><w:p><w:r><w:t>Catatan kaki sumber primer tahun 2024.</w:t></w:r></w:p></w:footnote>'
        f"</w:footnotes>"
    ).encode("utf-8")

    tmp_zip = str(path) + ".tmp"
    with zipfile.ZipFile(path, "r") as zin, zipfile.ZipFile(tmp_zip, "w") as zout:
        for item in zin.infolist():
            zout.writestr(item, zin.read(item.filename))
        zout.writestr("word/footnotes.xml", footnotes_xml)
    os.replace(tmp_zip, path)


def test_docx_textbox_equation_and_footnotes_extracted(tmp_path):
    docx_path = tmp_path / "complex.docx"
    _build_complex_docx(docx_path)

    plain = extract_text_from_file(str(docx_path))
    assert "Isi Kotak Diagram Penting" in plain
    assert "E=mc2" in plain
    assert "Catatan kaki sumber primer tahun 2024." in plain
    assert "---SEP---" not in plain

    rid = uuid.uuid4()
    report = SimpleNamespace(
        id=rid,
        audit_task=SimpleNamespace(document=SimpleNamespace(stored_filename="complex.docx", storage_path=str(docx_path))),
    )
    with patch("app.core.config.settings.UPLOAD_DIR", str(tmp_path)):
        html_out = extract_initial_document_html(report)
    assert html_out is not None
    assert "Isi Kotak Diagram Penting" in html_out
    assert "E=mc2" in html_out
    assert "<h3>Catatan Kaki</h3>" in html_out
    assert "<p>Catatan kaki sumber primer tahun 2024.</p>" in html_out
    assert "---SEP---" not in html_out


def test_pdf_strip_repeated_headers_footers_and_table_formatting():
    pages = [
        "Jurnal Riset Informatika Vol. 5 Hal. 1\nParagraf pembuka halaman satu membahas metodologi.",
        "Jurnal Riset Informatika Vol. 5 Hal. 2\nAnalisis eksperimen kedua menunjukkan peningkatan.",
        "Jurnal Riset Informatika Vol. 5 Hal. 3\nEvaluasi performa sistem berjalan sangat stabil.",
        "Jurnal Riset Informatika Vol. 5 Hal. 4\nKesimpulan akhir merangkum temuan penelitian.",
    ]
    cleaned = strip_repeated_headers_footers(pages)
    assert all("Jurnal Riset Informatika" not in p for p in cleaned)
    assert "Paragraf pembuka halaman satu membahas metodologi." in cleaned[0]
    assert "Kesimpulan akhir merangkum temuan penelitian." in cleaned[3]

    fake_page = SimpleNamespace(
        extract_text=lambda: "Ringkasan hasil pengujian.",
        extract_tables=lambda: [[["Metode", "Akurasi"], ["Winnowing", "94%"]]],
    )
    formatted = format_pdf_page_with_tables(fake_page)
    assert "Ringkasan hasil pengujian." in formatted
    assert "Metode | Akurasi" in formatted
    assert "Winnowing | 94%" in formatted


def test_tier1_filters_toc_code_and_cited_quotes():
    assert is_heading_or_too_short("Bab I ....... 4") is True
    assert is_heading_or_too_short("1.2 Ruang Lingkup .... 12") is True
    assert is_heading_or_too_short("def foo():") is True
    assert is_heading_or_too_short("SELECT id, name FROM users WHERE active = 1") is True
    assert is_heading_or_too_short("items.map((x) => {") is True
    assert is_heading_or_too_short('"Teori ini terbukti valid." (Sari, 2024)') is True
    assert is_heading_or_too_short("“Deteksi plagiarisme sangat efektif diterapkan pada dokumen akademik.” [1]") is True
    assert is_heading_or_too_short(
        "Implementasi algoritma Winnowing mampu mendeteksi kemiripan teks secara akurat pada naskah ilmiah."
    ) is False
