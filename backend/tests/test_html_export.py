import io
import os
import sys
import uuid
from types import SimpleNamespace
from unittest.mock import patch

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app.services.document_export_service import build_revised_document_response
from app.services.html_document_service import (
    delete_revised_html,
    html_to_plain_text,
    load_revised_html,
    plain_text_to_html,
    sanitize_editor_html,
    save_revised_html,
)
from app.services.html_export_renderer import render_html_to_docx, render_html_to_pdf


async def _read_stream(resp) -> bytes:
    return b"".join([p if isinstance(p, bytes) else p.encode("utf-8") async for p in resp.body_iterator])


def test_sanitize_editor_html_strips_dangerous_and_preserves_formatting():
    raw = (
        '<h1 onclick="alert(1)">Judul Utama</h1>'
        '<script>evil()</script><style>body{display:none}</style><iframe src="x"></iframe>'
        '<p style="color: red; text-align: CENTER" onmouseover="bad()">'
        'Teks <strong>tebal</strong>, <em>miring</em>, dan <u>garis</u>.</p>'
        '<ul><li>Poin A</li></ul><ol><li>Urut 1</li></ol>'
    )
    clean = sanitize_editor_html(raw)
    assert "script" not in clean and "evil()" not in clean
    assert "onclick" not in clean and "onmouseover" not in clean and "iframe" not in clean
    assert "<h1>Judul Utama</h1>" in clean
    assert '<p style="text-align: center">Teks <strong>tebal</strong>, <em>miring</em>, dan <u>garis</u>.</p>' in clean
    assert "<ul><li>Poin A</li></ul>" in clean and "<ol><li>Urut 1</li></ol>" in clean


def test_plain_text_conversions_and_sidecar_lifecycle(tmp_path):
    html_src = "<h1>Bab 1</h1><p>Baris satu<br/>Baris dua</p><ul><li>Item 1</li></ul>"
    plain = html_to_plain_text(html_src)
    assert plain == "Bab 1\n\nBaris satu\nBaris dua\n\nItem 1"
    assert plain_text_to_html("Satu & dua\nBaris\n\nTiga") == "<p>Satu &amp; dua<br/>Baris</p><p>Tiga</p>"

    rid = uuid.uuid4()
    with patch("app.services.html_document_service.settings.UPLOAD_DIR", str(tmp_path)):
        assert load_revised_html(rid) is None
        saved = save_revised_html(rid, "<p>Aman</p><script>x()</script>")
        assert saved == "<p>Aman</p>"
        assert load_revised_html(rid) == "<p>Aman</p>"
        delete_revised_html(rid)
        assert load_revised_html(rid) is None


def test_render_html_to_docx_preserves_structure_alignment_and_runs():
    html_doc = (
        "<h1>Judul Satu</h1><h2>Subjudul</h2><h3>Bagian</h3>"
        '<p style="text-align: center"><strong>Tebal</strong> <em>Miring</em> <u>Garis</u></p>'
        "<ul><li>Butir</li></ul><ol><li>Nomor</li></ol>"
    )
    raw = render_html_to_docx(html_doc)
    doc = docx.Document(io.BytesIO(raw))
    paras = doc.paragraphs
    assert paras[0].style.name == "Heading 1" and paras[0].text == "Judul Satu"
    assert paras[1].style.name == "Heading 2" and paras[2].style.name == "Heading 3"
    assert paras[3].alignment == WD_ALIGN_PARAGRAPH.CENTER
    assert [r.bold for r in paras[3].runs if r.text.strip()] == [True, False, False]
    assert [r.italic for r in paras[3].runs if r.text.strip()] == [False, True, False]
    assert [r.underline for r in paras[3].runs if r.text.strip()] == [False, False, True]
    assert paras[4].style.name == "List Bullet" and paras[4].text == "Butir"
    assert paras[5].style.name == "List Number" and paras[5].text == "Nomor"


def test_render_html_to_pdf_produces_valid_pdf():
    html_doc = (
        '<h1>Laporan</h1><p style="text-align: justify">Isi <b>tebal</b> &amp; <i>miring</i> <u>garis</u>.</p>'
        "<ul><li>Satu</li></ul><ol><li>Dua</li></ol>"
    )
    raw_pdf = render_html_to_pdf(html_doc)
    assert raw_pdf.startswith(b"%PDF")
    assert b"/Type /Page" in raw_pdf


async def test_export_uses_revised_html_sidecar_when_present(tmp_path):
    rid = uuid.uuid4()
    report = SimpleNamespace(id=rid, document_title="Naskah Uji.docx", audit_task=None)
    with patch("app.services.html_document_service.settings.UPLOAD_DIR", str(tmp_path)):
        save_revised_html(rid, "<h1>Revisi Kaya</h1><p>Paragraf <strong>baru</strong>.</p>")
        resp_docx = build_revised_document_response(report, [], "docx")
        resp_pdf = build_revised_document_response(report, [], "pdf")
    docx_bytes = await _read_stream(resp_docx)
    pdf_bytes = await _read_stream(resp_pdf)
    parsed = docx.Document(io.BytesIO(docx_bytes))
    assert parsed.paragraphs[0].text == "Revisi Kaya"
    assert parsed.paragraphs[1].text == "Paragraf baru."
    assert pdf_bytes.startswith(b"%PDF")
