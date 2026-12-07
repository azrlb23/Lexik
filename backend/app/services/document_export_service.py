from __future__ import annotations

import contextlib
import io
import logging
import re
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

import docx
from fastapi import HTTPException
from fastapi.responses import StreamingResponse
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from app.models.audit import AuditReport, AuditSentence
from app.services.html_document_service import html_to_plain_text, load_revised_html
from app.services.html_export_renderer import render_html_to_docx, render_html_to_pdf
from app.services.libreoffice_pdf_service import convert_docx_to_pdf_cached
from app.services.ooxml_pdf_renderer import render_ooxml_blocks_pdf
from app.services.ooxml_toc_guard import mark_update_fields_if_safe
from app.services.report_text_builder import build_structured_report_view
from app.services.working_docx_store import ensure_working_docx, original_source_path

_INTEGRITY_ERR = "EXPORT_INTEGRITY_FAILED: Hasil ekspor gagal melewati pemeriksaan integritas dokumen."
_DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

def _norm_ws(text: str) -> str: return " ".join((text or "").split())

def _is_heading(block: str) -> bool: return "\n" not in block and len(block) < 85 and not block.endswith((".", "!", "?", ";", ":"))


def _safe_filename(title: str | None, ext: str) -> str:
    raw = re.sub(r"\.(pdf|docx?|txt)$", "", str(title or "Naskah"), flags=re.IGNORECASE)
    clean = re.sub(r"_+", "_", re.sub(r"[^a-zA-Z0-9_\-]", "_", raw)).strip("_") or "Naskah"
    return f"revisi_{clean}.{ext}"


def _all_docx_paras(doc_obj: Any) -> list[Any]:
    return list(doc_obj.paragraphs) + [p for t in doc_obj.tables for r in t.rows for c in r.cells for p in c.paragraphs]


def _docx_plain_text(path: Path) -> str:
    try: return "\n".join(p.text for p in _all_docx_paras(docx.Document(str(path))) if p.text).strip()
    except Exception: return ""  # noqa: BLE001


def verify_export_integrity(exported_bytes: bytes, fmt: str, modified_sentences: list[str], structured_text: str) -> None:
    fmt_clean = (fmt or "").lower().strip()
    if not exported_bytes or not structured_text or not structured_text.strip(): raise HTTPException(status_code=500, detail=_INTEGRITY_ERR)
    if fmt_clean == "docx":
        try: doc_obj = docx.Document(io.BytesIO(exported_bytes))
        except Exception: raise HTTPException(status_code=500, detail=_INTEGRITY_ERR) from None
        extracted, expected = _norm_ws("\n".join(p.text for p in _all_docx_paras(doc_obj) if p.text)), _norm_ws(structured_text)
        if not extracted or len(extracted) < max(1, int(len(expected) * 0.5)) or any(_norm_ws(s) and _norm_ws(s) not in extracted for s in modified_sentences):
            raise HTTPException(status_code=500, detail=_INTEGRITY_ERR)
        return
    if fmt_clean == "pdf" and exported_bytes.startswith(b"%PDF") and re.search(rb"/Type\s*/Page(?![a-zA-Z])", exported_bytes): return
    raise HTTPException(status_code=500, detail=_INTEGRITY_ERR)


def _replace_para(para: Any, pairs: list[tuple[str, str]]) -> None:
    for old_t, new_t in pairs:
        if not old_t or old_t not in para.text: continue
        target = (f" {old_t}" if f" {old_t}" in para.text else (f"{old_t} " if f"{old_t} " in para.text else old_t)) if new_t == "" else old_t
        for run in para.runs:
            if target in run.text:
                run.text = run.text.replace(target, new_t, 1)
                break
        else: para.text = para.text.replace(target, new_t, 1)


def _render_docx_bytes(report: AuditReport, sentences: list[AuditSentence], structured_text: str, modified: list[str]) -> tuple[bytes, bool]:
    src = original_source_path(report)
    docx_path = src if src is not None and src.suffix.lower() == ".docx" else None
    if docx_path is not None:
        pairs = [
            (old_t, new_t) for s in sentences if getattr(s, "is_modified", False)
            for new_t in [(getattr(s, "current_text", None) or "").strip()]
            for cand in (getattr(s, "original_text", None), getattr(s, "sentence_text", None))
            for old_t in [(cand or "").strip()] if old_t and old_t != new_t
        ]
        try:
            doc_obj = docx.Document(str(docx_path))
            for para in _all_docx_paras(doc_obj): _replace_para(para, pairs)
            extracted = _norm_ws("\n".join(p.text for p in _all_docx_paras(doc_obj) if p.text))
            if all(_norm_ws(m) in extracted for m in modified if _norm_ws(m)):
                buf = io.BytesIO()
                doc_obj.save(buf)
                return buf.getvalue(), False
        except Exception as exc:  # noqa: BLE001
            logging.getLogger(__name__).warning("DOCX in-place export fallback ke plain-text: %s", exc)
    out = docx.Document()
    for block in (b.strip() for b in structured_text.split("\n\n") if b.strip()):
        out.add_heading(block, level=2) if _is_heading(block) else out.add_paragraph(block)
    buf = io.BytesIO()
    out.save(buf)
    return buf.getvalue(), True


def _render_pdf_bytes(structured_text: str) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=48, leftMargin=48, topMargin=48, bottomMargin=48)
    styles, story = getSampleStyleSheet(), []
    for block in (b.strip() for b in structured_text.split("\n\n") if b.strip()):
        safe, style = escape(block).replace("\n", "<br/>"), styles["Heading2"] if _is_heading(block) else styles["Normal"]
        story.extend([Paragraph(safe, style), Spacer(1, 6 if _is_heading(block) else 8)])
    if not story: story.append(Paragraph(escape(structured_text), styles["Normal"]))
    doc.build(story)
    return buf.getvalue()


def _export_working(working_path: Path, report_id: Any, title: str, fmt_clean: str, modified: list[str], expected: str) -> bytes | None:
    if fmt_clean == "docx":
        with contextlib.suppress(Exception): mark_update_fields_if_safe(working_path)
        raw_bytes = working_path.read_bytes()
        verify_export_integrity(raw_bytes, "docx", modified, expected)
        return raw_bytes
    pdf_path = convert_docx_to_pdf_cached(working_path, report_id)
    raw_bytes = pdf_path.read_bytes() if pdf_path is not None else render_ooxml_blocks_pdf(working_path, report_id, title, annotations=None)
    verify_export_integrity(raw_bytes, "pdf", [], expected or "pdf")
    return raw_bytes


def build_revised_document_response(report: AuditReport, sentences: list[AuditSentence], fmt: str) -> StreamingResponse:
    fmt_clean = (fmt or "").lower().strip()
    if fmt_clean not in ("docx", "pdf"): raise HTTPException(status_code=400, detail="INVALID_FORMAT: Format ekspor harus 'docx' atau 'pdf'.")
    working_path, used_fallback = ensure_working_docx(report), False
    modified = [(getattr(s, "current_text", None) or "").strip() for s in sentences if getattr(s, "is_modified", False) and (getattr(s, "current_text", None) or "").strip()]
    structured_text, _ = build_structured_report_view(report, [], sentences)
    expected = structured_text or getattr(report, "document_text", None) or (working_path and _docx_plain_text(working_path)) or ""
    title = str(getattr(report, "document_title", "") or "Naskah")
    raw_bytes = _export_working(working_path, getattr(report, "id", None), title, fmt_clean, modified, expected) if working_path is not None else None
    if raw_bytes is None:
        if revised_html := load_revised_html(getattr(report, "id", None)):
            raw_bytes = render_html_to_docx(revised_html) if fmt_clean == "docx" else render_html_to_pdf(revised_html)
            verify_export_integrity(raw_bytes, fmt_clean, [], html_to_plain_text(revised_html))
        else:
            text_out = expected or " ".join((getattr(s, "current_text", None) or getattr(s, "sentence_text", None) or "").strip() for s in sentences).strip()
            if not text_out or not text_out.strip(): raise HTTPException(status_code=400, detail="EMPTY_DOCUMENT: Naskah tidak memiliki konten untuk diekspor.")
            raw_bytes, used_fallback = _render_docx_bytes(report, sentences, text_out, modified) if fmt_clean == "docx" else (_render_pdf_bytes(text_out), False)
            verify_export_integrity(raw_bytes, fmt_clean, modified, text_out)
    filename, media_type = _safe_filename(getattr(report, "document_title", None), fmt_clean), _DOCX_MIME if fmt_clean == "docx" else "application/pdf"
    headers = {"Content-Disposition": f'attachment; filename="{filename}"', "Cache-Control": "no-cache"}
    if used_fallback: headers["X-Export-Fallback"] = "plain-text"
    return StreamingResponse(io.BytesIO(raw_bytes), media_type=media_type, headers=headers)
