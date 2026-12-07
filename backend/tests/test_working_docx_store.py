import uuid
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import docx
from reportlab.pdfgen import canvas

from app.services.working_docx_store import (
    delete_working_artifacts, ensure_working_docx, reset_working_docx, working_docx_hash, working_docx_path,
)


def _make_report(rid: uuid.UUID, src_path: Path) -> SimpleNamespace:
    doc = SimpleNamespace(storage_path=str(src_path), stored_filename=src_path.name)
    return SimpleNamespace(id=rid, audit_task=SimpleNamespace(document=doc))


def _make_macro_docx(dest: Path) -> None:
    doc = docx.Document()
    doc.add_paragraph("Paragraf asli bebas makro.")
    doc.save(str(dest))
    raw_tmp = dest.with_suffix(".raw.zip")
    with zipfile.ZipFile(dest, "r") as zin, zipfile.ZipFile(raw_tmp, "w") as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "[Content_Types].xml":
                data = data.replace(b"wordprocessingml.document.main+xml", b"wordprocessingml.document.macroEnabled.main+xml")
            zout.writestr(item.filename, data)
        zout.writestr("word/vbaProject.bin", b"FAKE_VBA_BINARY")
        zout.writestr("word/vbaData.xml", b"<vbaData/>")
    raw_tmp.replace(dest)


def test_ensure_working_docx_clones_and_strips_vba_macros(tmp_path):
    src, rid = tmp_path / "source.docm", uuid.uuid4()
    _make_macro_docx(src)
    with patch("app.services.working_docx_store.settings.UPLOAD_DIR", str(tmp_path)):
        working = ensure_working_docx(_make_report(rid, src))
        assert working is not None and working == working_docx_path(rid) and working.is_file()
        with zipfile.ZipFile(working, "r") as zf:
            names = zf.namelist()
            assert "word/vbaProject.bin" not in names and "word/vbaData.xml" not in names
            ct = zf.read("[Content_Types].xml").decode("utf-8")
            assert "macroEnabled.main+xml" not in ct and "wordprocessingml.document.main+xml" in ct
        assert [p.text for p in docx.Document(str(working)).paragraphs] == ["Paragraf asli bebas makro."]


def test_ensure_working_docx_converts_pdf_via_pdf2docx(tmp_path):
    pdf_path, rid = tmp_path / "sample.pdf", uuid.uuid4()
    c = canvas.Canvas(str(pdf_path))
    c.drawString(72, 720, "VeriText PDF Bootstrap Test")
    c.save()
    with patch("app.services.working_docx_store.settings.UPLOAD_DIR", str(tmp_path)):
        working = ensure_working_docx(_make_report(rid, pdf_path))
        assert working is not None and working.is_file()
        assert "VeriText PDF Bootstrap Test" in " ".join(p.text for p in docx.Document(str(working)).paragraphs)


def test_hash_reset_and_delete_working_artifacts(tmp_path):
    src, rid = tmp_path / "origin.docx", uuid.uuid4()
    doc = docx.Document()
    doc.add_paragraph("Versi awal.")
    doc.save(str(src))
    report = _make_report(rid, src)
    with patch("app.services.working_docx_store.settings.UPLOAD_DIR", str(tmp_path)):
        assert working_docx_hash(rid) is None
        working = ensure_working_docx(report)
        assert working is not None
        h1 = working_docx_hash(rid)
        assert h1 is not None and len(h1) == 16
        edited = docx.Document(str(working))
        edited.add_paragraph("Tambahan revisi.")
        edited.save(str(working))
        assert working_docx_hash(rid) != h1

        pdf_cache, html_sidecar, assets_dir = tmp_path / f"{rid}.abc123.pdf", tmp_path / f"{rid}.revised.html", tmp_path / f"{rid}_assets"
        pdf_cache.write_bytes(b"%PDF-1.4")
        html_sidecar.write_text("<p>old</p>", encoding="utf-8")
        assets_dir.mkdir()
        (assets_dir / "img.png").write_bytes(b"PNG")

        assert reset_working_docx(report) is not None and working_docx_hash(rid) == h1
        assert not pdf_cache.exists() and not html_sidecar.exists()

        pdf_cache.write_bytes(b"%PDF-1.4")
        html_sidecar.write_text("<p>old</p>", encoding="utf-8")
        delete_working_artifacts(rid)
        assert not working.exists() and not pdf_cache.exists() and not html_sidecar.exists() and not assets_dir.exists()
