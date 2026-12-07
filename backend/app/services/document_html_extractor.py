from __future__ import annotations

import hashlib
import hmac
import html
import logging
import shutil
from pathlib import Path
from typing import Any

from app.core.config import settings
from app.engine.docx_extra_extractor import extract_docx_notes, extract_paragraph_full_text
from app.models.audit import AuditReport
from app.services.html_document_service import plain_text_to_html

logger = logging.getLogger(__name__)
_A_BLIP = "{http://schemas.openxmlformats.org/drawingml/2006/main}blip"
_R_EMBED = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed"
_IMG_EXTS = frozenset({"png", "jpg", "jpeg", "gif", "webp"})


def _asset_sig(report_id: Any, filename: str) -> str:
    return hmac.new(settings.SECRET_KEY.encode("utf-8"), f"{report_id}:{filename}".encode("utf-8"), hashlib.sha256).hexdigest()[:24]


def sign_asset_url(report_id: Any, filename: str) -> str:
    """Menghasilkan URL aset bertanda tangan HMAC untuk gambar laporan."""
    return f"/api/v1/reports/{report_id}/assets/{filename}?sig={_asset_sig(report_id, filename)}"


def verify_asset_sig(report_id: Any, filename: str, sig: str) -> bool:
    """Memverifikasi tanda tangan HMAC URL aset secara constant-time."""
    return bool(filename and sig and hmac.compare_digest(_asset_sig(report_id, filename), sig))


def delete_report_assets(report_id: Any) -> None:
    """Menghapus direktori aset gambar milik laporan secara rekursif."""
    rid = Path(str(report_id)).name if report_id is not None else ""
    if rid: shutil.rmtree(Path(settings.UPLOAD_DIR) / f"{rid}_assets", ignore_errors=True)


def _resolve_source_path(report: AuditReport) -> Path | None:
    doc = getattr(getattr(report, "audit_task", None), "document", None)
    if not doc: return None
    stored = getattr(doc, "stored_filename", None)
    for cand in (getattr(doc, "storage_path", None), (Path(settings.UPLOAD_DIR) / str(stored)) if stored else None):
        if cand and Path(str(cand)).is_file(): return Path(str(cand))
    return None


def _table_rows_to_html(rows: list[list[str]]) -> str:
    clean = [[html.escape(c.strip(), quote=False).replace("\n", "<br/>") for c in r] for r in rows if any(c.strip() for c in r)]
    if not clean: return ""
    if len(clean) == 1:
        return f"<table><tbody><tr>{''.join(f'<td>{c}</td>' for c in clean[0])}</tr></tbody></table>"
    head = f"<thead><tr>{''.join(f'<th>{c}</th>' for c in clean[0])}</tr></thead>"
    body = "".join(f"<tr>{''.join(f'<td>{c}</td>' for c in r)}</tr>" for r in clean[1:])
    return f"<table>{head}<tbody>{body}</tbody></table>"


def _runs_to_html(para: Any) -> str:
    chunks: list[str] = []
    for run in para.runs:
        if not run.text: continue
        t = html.escape(run.text, quote=False).replace("\n", "<br/>")
        if run.underline: t = f"<u>{t}</u>"
        if run.italic: t = f"<em>{t}</em>"
        if run.bold: t = f"<strong>{t}</strong>"
        chunks.append(t)
    extra = extract_paragraph_full_text(para._p)
    if chunks and (not extra or len(extra) <= len(" ".join((para.text or "").split())) + 1):
        return "".join(chunks)
    fallback = extra or para.text
    return html.escape(fallback, quote=False).replace("\n", "<br/>") if fallback else ""


def _para_tag_html(para: Any) -> str:
    inner = _runs_to_html(para)
    if not inner.strip(): return ""
    style = (para.style.name or "").lower() if para.style else ""
    if style.startswith("heading 1") or style == "title": return f"<h1>{inner}</h1>"
    if style.startswith("heading 2"): return f"<h2>{inner}</h2>"
    if style.startswith("heading 3"): return f"<h3>{inner}</h3>"
    if "list number" in style: return f"<ol><li>{inner}</li></ol>"
    if "list" in style: return f"<ul><li>{inner}</li></ul>"
    return f"<p>{inner}</p>"


def _extract_docx_html(src_path: Path, report_id: Any, assets_dir: Path) -> str | None:
    import docx
    from docx.table import Table
    from docx.text.paragraph import Paragraph
    doc, parts, img_idx = docx.Document(str(src_path)), [], 0
    for child in doc.element.body:
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "p":
            if block := _para_tag_html(Paragraph(child, doc)): parts.append(block)
            for blip in child.findall(f".//{_A_BLIP}"):
                part = doc.part.related_parts.get(blip.get(_R_EMBED) or "")
                if part is None or not getattr(part, "blob", None): continue
                img_idx += 1
                ext = Path(str(getattr(part, "partname", ""))).suffix.lstrip(".").lower()
                fname = f"img_{img_idx}.{ext if ext in _IMG_EXTS else 'png'}"
                assets_dir.mkdir(parents=True, exist_ok=True)
                (assets_dir / fname).write_bytes(part.blob)
                parts.append(f'<img src="{sign_asset_url(report_id, fname)}" alt="Gambar dokumen" />')
        elif tag == "tbl":
            if tbl := _table_rows_to_html([[c.text or "" for c in r.cells] for r in Table(child, doc).rows]): parts.append(tbl)
    if notes := extract_docx_notes(str(src_path)):
        parts.extend(["<h3>Catatan Kaki</h3>", *(f"<p>{html.escape(n, quote=False)}</p>" for n in notes)])
    return "".join(parts) or None


def _extract_pdf_html(src_path: Path, report_id: Any, assets_dir: Path) -> str | None:
    import pdfplumber
    parts, img_total = [], 0
    with pdfplumber.open(str(src_path)) as pdf:
        for idx, page in enumerate(pdf.pages, start=1):
            if txt := plain_text_to_html(page.extract_text() or ""): parts.append(txt)
            for raw_tbl in page.extract_tables() or []:
                if tbl := _table_rows_to_html([[(c or "") for c in row] for row in raw_tbl]): parts.append(tbl)
            px0, ptop, px1, pbot = page.bbox
            for j, img in enumerate(page.images or [], start=1):
                if img_total >= 10: break
                if float(img.get("width", 0)) <= 24 or float(img.get("height", 0)) <= 24: continue
                box = (max(px0, float(img["x0"])), max(ptop, float(img["top"])), min(px1, float(img["x1"])), min(pbot, float(img["bottom"])))
                if box[2] <= box[0] or box[3] <= box[1]: continue
                try:
                    fname = f"p{idx}_img{j}.png"
                    assets_dir.mkdir(parents=True, exist_ok=True)
                    page.crop(box).to_image(resolution=144).original.save(assets_dir / fname)
                    img_total += 1
                    parts.append(f'<img src="{sign_asset_url(report_id, fname)}" alt="Gambar halaman {idx}" />')
                except Exception as exc:  # noqa: BLE001
                    logger.debug("Gagal ekstrak gambar PDF halaman %s: %s", idx, exc)
    return "".join(parts) or None


def extract_initial_document_html(report: AuditReport) -> str | None:
    """Mengekstrak HTML awal kaya (teks, tabel, gambar) dari berkas asli laporan."""
    src_path = _resolve_source_path(report)
    rid = Path(str(getattr(report, "id", "") or "")).name
    if src_path is None or not rid: return None
    assets_dir, ext = Path(settings.UPLOAD_DIR) / f"{rid}_assets", src_path.suffix.lower()
    try:
        if ext == ".docx": return _extract_docx_html(src_path, rid, assets_dir)
        if ext == ".pdf": return _extract_pdf_html(src_path, rid, assets_dir)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Gagal ekstrak HTML awal untuk laporan %s: %s", rid, exc)
    return None
