import io
import os
import sys
import uuid
from types import SimpleNamespace
from unittest.mock import patch

import docx
from fastapi.testclient import TestClient
from PIL import Image

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app.engine.file_text_extractor import extract_text_from_file
from app.main import app
from app.services.annotated_pdf_service import build_annotated_pdf_response
from app.services.document_html_extractor import delete_report_assets, extract_initial_document_html, verify_asset_sig
from app.services.html_document_service import html_to_plain_text, sanitize_editor_html
from app.services.html_export_renderer import render_html_to_docx, render_html_to_pdf


def _build_rich_docx(docx_path, img_path):
    Image.new("RGB", (10, 10), color=(20, 90, 180)).save(img_path)
    doc = docx.Document()
    doc.add_heading("Bab Satu Pendahuluan", level=1)
    p = doc.add_paragraph()
    r = p.add_run("Paragraf tebal uji.")
    r.bold = True
    tbl = doc.add_table(rows=2, cols=2)
    tbl.cell(0, 0).text, tbl.cell(0, 1).text = "Kolom A", "Kolom B"
    tbl.cell(1, 0).text, tbl.cell(1, 1).text = "Nilai 1", "Nilai 2"
    doc.add_picture(str(img_path))
    doc.save(docx_path)


def test_docx_rich_extract_sanitize_asset_serve_and_export(tmp_path):
    docx_path = tmp_path / "rich.docx"
    img_path = tmp_path / "tiny.png"
    _build_rich_docx(docx_path, img_path)

    extracted_txt = extract_text_from_file(str(docx_path))
    assert "Bab Satu Pendahuluan" in extracted_txt
    assert "Kolom A | Kolom B" in extracted_txt
    assert "Nilai 1 | Nilai 2" in extracted_txt

    rid = uuid.uuid4()
    report = SimpleNamespace(
        id=rid,
        audit_task=SimpleNamespace(document=SimpleNamespace(stored_filename="rich.docx", storage_path=str(docx_path))),
    )
    with patch("app.core.config.settings.UPLOAD_DIR", str(tmp_path)):
        raw_html = extract_initial_document_html(report)
        assert raw_html is not None
        assert "<h1>Bab Satu Pendahuluan</h1>" in raw_html
        assert "<strong>Paragraf tebal uji.</strong>" in raw_html
        assert "<table><thead><tr><th>Kolom A</th><th>Kolom B</th></tr></thead>" in raw_html
        assert "<tbody><tr><td>Nilai 1</td><td>Nilai 2</td></tr></tbody></table>" in raw_html
        assert f"/api/v1/reports/{rid}/assets/img_1.png?sig=" in raw_html

        dirty = raw_html + '<img src="https://evil.com/x.png" alt="Jahat" />'
        clean = sanitize_editor_html(dirty)
        assert "evil.com" not in clean
        assert f"/api/v1/reports/{rid}/assets/img_1.png?sig=" in clean
        assert "Kolom A | Kolom B\nNilai 1 | Nilai 2" in html_to_plain_text(clean)

        sig = raw_html.split("?sig=")[1].split('"')[0]
        assert verify_asset_sig(rid, "img_1.png", sig) is True
        assert verify_asset_sig(rid, "img_1.png", "wrongsig") is False

        client = TestClient(app)
        assert client.get(f"/api/v1/reports/{rid}/assets/img_1.png?sig={sig}").status_code == 200
        assert client.get(f"/api/v1/reports/{rid}/assets/img_1.png?sig=bad").status_code == 403

        docx_bytes = render_html_to_docx(clean)
        out_doc = docx.Document(io.BytesIO(docx_bytes))
        assert out_doc.paragraphs[0].text == "Bab Satu Pendahuluan"
        assert len(out_doc.tables) == 1
        assert out_doc.tables[0].cell(1, 1).text == "Nilai 2"
        assert len(out_doc.inline_shapes) == 1

        pdf_bytes = render_html_to_pdf(clean)
        assert pdf_bytes.startswith(b"%PDF")
        assert b"/Type /Page" in pdf_bytes

        delete_report_assets(rid)
        assert not (tmp_path / f"{rid}_assets").exists()


async def test_annotated_pdf_renders_rich_docx_with_table_image_and_highlights(tmp_path):
    docx_path, img_path = tmp_path / "rich.docx", tmp_path / "tiny.png"
    _build_rich_docx(docx_path, img_path)
    rid = uuid.uuid4()
    s0 = SimpleNamespace(
        id=uuid.uuid4(), sentence_index=0, sentence_text="Paragraf tebal uji.",
        original_text="Paragraf tebal uji.", current_text="Paragraf tebal uji.",
        is_modified=False, start_char=23, end_char=42,
    )
    annos = [{"sentence_id": str(s0.id), "start": 23, "end": 42, "color": "RED", "text_snippet": "Paragraf tebal uji."}]
    report = SimpleNamespace(
        id=rid, document_title="rich.docx", heatmap_annotations=annos,
        audit_task=SimpleNamespace(document=SimpleNamespace(stored_filename="rich.docx", storage_path=str(docx_path))),
    )
    with patch("app.core.config.settings.UPLOAD_DIR", str(tmp_path)):
        resp = build_annotated_pdf_response(report, [s0])
        pdf_bytes = b"".join([p if isinstance(p, bytes) else p.encode("utf-8") async for p in resp.body_iterator])
        delete_report_assets(rid)
    assert resp.media_type == "application/pdf"
    assert pdf_bytes.startswith(b"%PDF")
    assert b"/Type /Page" in pdf_bytes
    assert b"/Subtype /Image" in pdf_bytes
