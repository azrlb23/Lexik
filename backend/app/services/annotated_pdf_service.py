from __future__ import annotations

import io
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

from fastapi import HTTPException
from fastapi.responses import StreamingResponse
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from app.models.audit import AuditReport, AuditSentence
from app.services.annotated_pdf_html import render_annotated_html_pdf
from app.services.document_html_extractor import extract_initial_document_html
from app.services.html_document_service import load_revised_html
from app.services.libreoffice_pdf_service import convert_docx_to_pdf_cached
from app.services.ooxml_pdf_renderer import _highlight_hex, render_ooxml_blocks_pdf
from app.services.pdf_brand_backdrop import FONT_BOLD, FONT_REG, draw_lexik_mark_on_canvas
from app.services.pdf_native_highlighter import annotate_native_pdf_bytes
from app.services.report_text_builder import build_structured_report_view
from app.services.working_docx_store import ensure_working_docx, original_source_path, working_docx_path


def _is_heading(block: str) -> bool:
    return "\n" not in block and len(block) < 85 and not block.endswith((".", "!", "?", ";", ":"))


def _fmt_segment(seg: str) -> str:
    return escape(seg).replace("\n", "<br/>")


def _markup_paragraph(text_slice: str, start_offset: int, annotations: list[dict[str, Any]]) -> str:
    end_offset = start_offset + len(text_slice)
    spans: list[tuple[int, int, str]] = []
    for raw in annotations or []:
        if not isinstance(raw, dict):
            continue
        try:
            a_start = int(raw.get("start", 0))
            a_end = int(raw.get("end", 0))
        except (TypeError, ValueError):
            continue
        lo = max(start_offset, a_start)
        hi = min(end_offset, a_end)
        if lo < hi:
            spans.append((lo, hi, _highlight_hex(raw)))

    spans.sort(key=lambda item: (item[0], item[1]))
    parts: list[str] = []
    cursor = start_offset
    for lo, hi, hex_color in spans:
        lo_clamped = max(lo, cursor)
        if lo_clamped >= hi:
            continue
        if lo_clamped > cursor:
            parts.append(_fmt_segment(text_slice[cursor - start_offset : lo_clamped - start_offset]))
        seg = _fmt_segment(text_slice[lo_clamped - start_offset : hi - start_offset])
        parts.append(f'<font backColor="{hex_color}">{seg}</font>')
        cursor = hi

    if cursor < end_offset:
        parts.append(_fmt_segment(text_slice[cursor - start_offset :]))
    return "".join(parts)


def _draw_page_chrome(title: str):
    clean_title = (title or "Naskah").strip()[:64]

    def _draw(canvas: Any, doc: Any) -> None:
        canvas.saveState()
        page_w, page_h = A4
        draw_lexik_mark_on_canvas(canvas, 48, page_h - 32, 10)
        canvas.setFillColor(colors.HexColor("#101820"))
        canvas.setFont(FONT_BOLD, 8.5)
        canvas.drawString(62, page_h - 29, "lexik")
        canvas.setFont(FONT_REG, 8)
        canvas.setFillColor(colors.HexColor("#64748B"))
        canvas.drawRightString(page_w - 48, page_h - 29, f"Laporan Analisis Orisinalitas  |  {clean_title}")
        canvas.setStrokeColor(colors.HexColor("#E5E7EB"))
        canvas.setLineWidth(0.5)
        canvas.line(48, page_h - 36, page_w - 48, page_h - 36)
        canvas.line(48, 34, page_w - 48, 34)
        canvas.drawString(48, 22, "Lexik  ·  Dokumen Teranotasi")
        canvas.setFillColor(colors.HexColor("#101820"))
        canvas.drawRightString(page_w - 48, 22, f"Halaman {doc.page}")
        canvas.restoreState()

    return _draw


def _render_annotated_pdf(document_text: str, annotations: list[dict[str, Any]], title: str) -> bytes:
    buf, styles = io.BytesIO(), getSampleStyleSheet()
    doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=48, leftMargin=48, topMargin=48, bottomMargin=48)
    body_style = ParagraphStyle("AnnotatedBody", parent=styles["Normal"], fontName=FONT_REG, leading=16)
    story: list[Any] = []
    pos = 0
    for raw_block in document_text.split("\n\n"):
        if block := raw_block.strip():
            is_head = _is_heading(block)
            markup = _markup_paragraph(block, pos + raw_block.find(block), annotations)
            story.extend([Paragraph(markup, styles["Heading2"] if is_head else body_style), Spacer(1, 6 if is_head else 8)])
        pos += len(raw_block) + 2
    if not story:
        story.append(Paragraph(_markup_paragraph(document_text, 0, annotations), body_style))
    drawer = _draw_page_chrome(title)
    doc.build(story, onFirstPage=drawer, onLaterPages=drawer)
    return buf.getvalue()


def _resolve_pdf_sources(report: AuditReport, sentences: list[AuditSentence]) -> tuple[Path | None, Path | None]:
    rid = getattr(report, "id", None)
    src = original_source_path(report)
    has_edits = any(getattr(s, "is_modified", False) for s in (sentences or [])) or bool(load_revised_html(rid))
    has_working = bool(rid) and working_docx_path(rid).is_file()
    if src is not None and src.suffix.lower() == ".pdf" and not has_edits and not has_working:
        return src, None
    working_path = ensure_working_docx(report)
    native_pdf = convert_docx_to_pdf_cached(working_path, rid) if working_path is not None else None
    return native_pdf, working_path


def build_annotated_pdf_response(report: AuditReport, sentences: list[AuditSentence]) -> StreamingResponse:
    raw_annotations = list(getattr(report, "heatmap_annotations", None) or [])
    document_text, aligned_annotations = build_structured_report_view(report, raw_annotations, sentences)
    native_pdf, working_path = _resolve_pdf_sources(report, sentences)
    title = str(getattr(report, "document_title", None) or "Naskah")
    if native_pdf is not None:
        pdf_bytes = annotate_native_pdf_bytes(native_pdf, aligned_annotations)
    elif working_path is not None:
        pdf_bytes = render_ooxml_blocks_pdf(working_path, getattr(report, "id", None), title, annotations=aligned_annotations)
    else:
        doc_html = load_revised_html(getattr(report, "id", None)) or extract_initial_document_html(report)
        has_rich_html = bool(doc_html and ("<img" in doc_html.lower() or "<table" in doc_html.lower()))
        if not has_rich_html and (not document_text or not document_text.strip()):
            raise HTTPException(status_code=400, detail="EMPTY_DOCUMENT")
        if has_rich_html and doc_html:
            pdf_bytes = render_annotated_html_pdf(doc_html, aligned_annotations, _highlight_hex, _draw_page_chrome(title))
        else:
            pdf_bytes = _render_annotated_pdf(document_text or "", aligned_annotations, title)
    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": 'inline; filename="preview.pdf"', "Cache-Control": "no-cache"},
    )
