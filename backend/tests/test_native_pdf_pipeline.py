from __future__ import annotations

import io
import os
import sys
import uuid
from types import SimpleNamespace
from unittest.mock import patch

import docx
import fitz

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path: sys.path.insert(0, BACKEND_DIR)

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

from app.services.annotated_pdf_service import build_annotated_pdf_response
from app.services.document_export_service import build_revised_document_response
from app.services.libreoffice_pdf_service import convert_docx_to_pdf_cached
from app.services.ooxml_pdf_renderer import render_ooxml_blocks_pdf
from app.services.pdf_native_highlighter import annotate_native_pdf_bytes
from app.services.working_docx_store import working_docx_hash, working_docx_path

async def _read_stream(resp) -> bytes:
    return b"".join([p if isinstance(p, bytes) else p.encode("utf-8") async for p in resp.body_iterator])

def _make_pdf(path, lines: list[str]) -> None:
    doc = fitz.open()
    page = doc.new_page()
    for i, line in enumerate(lines): page.insert_text((72, 72 + i * 24), line)
    doc.save(str(path))
    doc.close()


def test_annotate_native_pdf_bytes_adds_pymupdf_highlights(tmp_path):
    pdf_path = tmp_path / "sample.pdf"
    _make_pdf(pdf_path, [
        "Kalimat leksikal merah untuk uji sorotan asli.",
        "Kalimat semantik oranye panjang sekali.",
        "Kalimat perbaikan hijau terverifikasi.",
    ])
    annos = [
        {"color": "RED", "text_snippet": "Kalimat leksikal merah untuk uji sorotan asli."},
        {"color": "ORANGE", "text_snippet": "Kalimat semantik oranye panjang sekali."},
        {"color": "RESOLVED_GREEN", "text_snippet": "Kalimat perbaikan hijau terverifikasi."},
        {"color": "YELLOW", "text_snippet": "Pendek"},
    ]
    out_bytes = annotate_native_pdf_bytes(pdf_path, annos)
    assert out_bytes.startswith(b"%PDF")
    assert b"/Subtype /Highlight" in out_bytes or b"/Subtype/Highlight" in out_bytes
    parsed = fitz.open(stream=out_bytes, filetype="pdf")
    annots = list(parsed[0].annots())
    parsed.close()
    assert len(annots) == 3


async def test_export_serves_working_docx_directly_without_rebuilding(tmp_path):
    rid = uuid.uuid4()
    with patch("app.core.config.settings.UPLOAD_DIR", str(tmp_path)):
        w_path = working_docx_path(rid)
        doc = docx.Document()
        doc.add_paragraph("Paragraf asli dari working docx.")
        tbl = doc.add_table(rows=1, cols=2)
        tbl.cell(0, 0).text, tbl.cell(0, 1).text = "Kolom Kiri", "Kolom Kanan"
        doc.save(str(w_path))
        expected = w_path.read_bytes()
        resp = build_revised_document_response(SimpleNamespace(id=rid, document_title="Skripsi.docx", audit_task=None), [], "docx")
        actual = await _read_stream(resp)
    assert resp.headers.get("X-Export-Fallback") is None
    parsed = docx.Document(io.BytesIO(actual))
    assert parsed.paragraphs[0].text == "Paragraf asli dari working docx."
    assert parsed.tables[0].cell(0, 1).text == "Kolom Kanan" and len(actual) == len(expected)


def test_convert_docx_to_pdf_cached_missing_soffice_and_cache_hit(tmp_path):
    rid = uuid.uuid4()
    with patch("app.core.config.settings.UPLOAD_DIR", str(tmp_path)):
        w_path = working_docx_path(rid)
        d = docx.Document()
        d.add_paragraph("Isi uji konversi cache PDF.")
        d.save(str(w_path))
        rev_hash = working_docx_hash(rid)
        with patch("app.services.libreoffice_pdf_service.find_soffice_binary", return_value=None):
            assert convert_docx_to_pdf_cached(w_path, rid) is None
        cached_pdf = tmp_path / f"{rid}.{rev_hash}.pdf"
        _make_pdf(cached_pdf, ["Isi uji konversi cache PDF."])
        with patch("app.services.libreoffice_pdf_service.find_soffice_binary", side_effect=AssertionError("Harusnya pakai cache")):
            assert convert_docx_to_pdf_cached(w_path, rid) == cached_pdf


async def test_annotated_pdf_uses_original_pdf_directly_when_unedited(tmp_path):
    rid, orig_pdf = uuid.uuid4(), tmp_path / "asli.pdf"
    _make_pdf(orig_pdf, ["Kalimat asli pada PDF tanpa suntingan."])
    s0 = SimpleNamespace(id=uuid.uuid4(), sentence_index=0, sentence_text="Kalimat asli pada PDF tanpa suntingan.", original_text="Kalimat asli pada PDF tanpa suntingan.", current_text="Kalimat asli pada PDF tanpa suntingan.", is_modified=False, start_char=0, end_char=38)
    report = SimpleNamespace(id=rid, document_title="asli.pdf", heatmap_annotations=[{"sentence_id": str(s0.id), "start": 0, "end": 38, "color": "RED", "text_snippet": s0.sentence_text}], audit_task=SimpleNamespace(document=SimpleNamespace(stored_filename="asli.pdf", storage_path=str(orig_pdf))))
    with patch("app.core.config.settings.UPLOAD_DIR", str(tmp_path)):
        out = await _read_stream(build_annotated_pdf_response(report, [s0]))
    assert out.startswith(b"%PDF") and (b"/Subtype /Highlight" in out or b"/Subtype/Highlight" in out)


def test_render_ooxml_blocks_pdf_fidelity_fonts_pagebreak_table_and_highlights(tmp_path):
    rid, d_path, doc = uuid.uuid4(), tmp_path / "ooxml.docx", docx.Document()
    p1 = doc.add_paragraph()
    p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p1.add_run("Kalimat terdeteksi merah pada naskah.").font.name = "Times New Roman"
    doc.add_page_break()
    doc.add_paragraph().add_run("Halaman kedua berisi tabel.").font.name = "Times New Roman"
    tbl = doc.add_table(rows=1, cols=2)
    tbl.cell(0, 0).text, tbl.cell(0, 1).text = "Judul", "Nilai"
    tbl.cell(0, 0)._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="E2E8F0"/>'))
    doc.save(str(d_path))
    annos = [{"color": "RED", "text_snippet": "Kalimat terdeteksi merah pada naskah."}]
    with patch("app.core.config.settings.UPLOAD_DIR", str(tmp_path)):
        pdf_bytes = render_ooxml_blocks_pdf(d_path, rid, "Skripsi Uji", annotations=annos)
    assert pdf_bytes.startswith(b"%PDF") and b"Times-Roman" in pdf_bytes
    parsed = fitz.open(stream=pdf_bytes, filetype="pdf")
    p0_fills = [tuple(round(c, 2) for c in d["fill"]) for d in parsed[0].get_drawings() if d.get("fill")]
    p1_fills = [tuple(round(c, 2) for c in d["fill"]) for d in parsed[1].get_drawings() if d.get("fill")]
    assert len(parsed) == 2 and "Judul" in parsed[1].get_text()
    assert (1.0, 0.89, 0.89) in p0_fills and (0.89, 0.91, 0.94) in p1_fills
    parsed.close()


def test_render_ooxml_blocks_pdf_toc_tab_leader_table(tmp_path):
    rid, d_path, doc = uuid.uuid4(), tmp_path / "toc.docx", docx.Document()
    p = doc.add_paragraph()
    p._p.get_or_add_pPr().append(parse_xml(f'<w:tabs {nsdecls("w")}><w:tab w:val="right" w:leader="dot" w:pos="9000"/></w:tabs>'))
    p._p.append(parse_xml(f'<w:r {nsdecls("w")}><w:t>1.1. Pendahuluan</w:t><w:tab/><w:t>4</w:t></w:r>'))
    doc.save(str(d_path))
    with patch("app.core.config.settings.UPLOAD_DIR", str(tmp_path)):
        pdf_bytes = render_ooxml_blocks_pdf(d_path, rid, "TOC Uji", annotations=[])
    assert pdf_bytes.startswith(b"%PDF") and "1.1. Pendahuluan" in fitz.open(stream=pdf_bytes, filetype="pdf")[0].get_text()
