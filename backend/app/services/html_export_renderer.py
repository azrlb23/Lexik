from __future__ import annotations

import io
from xml.sax.saxutils import escape

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from app.services.html_export_assets import add_docx_image, add_docx_table, build_pdf_image, build_pdf_table
from app.services.html_export_blocks import parse_export_blocks

_DOCX_ALIGN = {"left": WD_ALIGN_PARAGRAPH.LEFT, "center": WD_ALIGN_PARAGRAPH.CENTER, "right": WD_ALIGN_PARAGRAPH.RIGHT, "justify": WD_ALIGN_PARAGRAPH.JUSTIFY}
_PDF_ALIGN = {"left": TA_LEFT, "center": TA_CENTER, "right": TA_RIGHT, "justify": TA_JUSTIFY}
_HEADING_TAGS = frozenset({"h1", "h2", "h3"})
_PDF_BASE = {"h1": "Heading1", "h2": "Heading2", "h3": "Heading3"}


def render_html_to_docx(html_str: str) -> bytes:
    """Merender HTML terformat menjadi berkas DOCX."""
    doc, blocks = docx.Document(), parse_export_blocks(html_str)
    for blk in blocks:
        if blk.kind == "table": add_docx_table(doc, blk.rows)
        elif blk.kind == "img": add_docx_image(doc, blk.src)
        else:
            if blk.kind in _HEADING_TAGS: para = doc.add_heading("", level=int(blk.kind[1]))
            elif blk.kind in ("ul_li", "ol_li"): para = doc.add_paragraph(style="List Number" if blk.kind == "ol_li" else "List Bullet")
            else: para = doc.add_paragraph()
            if blk.align in _DOCX_ALIGN: para.alignment = _DOCX_ALIGN[blk.align]
            for text, marks in blk.runs:
                if text == "\n": para.add_run().add_break()
                else:
                    run = para.add_run(text)
                    run.bold, run.italic, run.underline = "b" in marks, "i" in marks, "u" in marks
    if not blocks: doc.add_paragraph("")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _pdf_run_markup(text: str, marks: frozenset[str]) -> str:
    if text == "\n": return "<br/>"
    chunk = escape(text)
    for tag in ("u", "i", "b"):
        if tag in marks: chunk = f"<{tag}>{chunk}</{tag}>"
    return chunk


def render_html_to_pdf(html_str: str) -> bytes:
    """Merender HTML terformat menjadi dokumen PDF A4 menggunakan ReportLab."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=48, leftMargin=48, topMargin=48, bottomMargin=48)
    base_styles, style_cache, ol_counts, story = getSampleStyleSheet(), {}, {}, []
    for blk in parse_export_blocks(html_str):
        if blk.kind == "table":
            if tbl := build_pdf_table(blk.rows, base_styles["Normal"], _pdf_run_markup): story.extend([tbl, Spacer(1, 8)])
        elif blk.kind == "img":
            if img := build_pdf_image(blk.src): story.extend([img, Spacer(1, 8)])
        else:
            base_name, is_li = _PDF_BASE.get(blk.kind, "Normal"), blk.kind in ("ul_li", "ol_li")
            key = (base_name, blk.align, is_li)
            if key not in style_cache:
                parent = base_styles[base_name]
                style_cache[key] = ParagraphStyle(f"{base_name}_{blk.align or 'd'}_{int(is_li)}", parent=parent, alignment=_PDF_ALIGN.get(blk.align or "", parent.alignment), leftIndent=16 if is_li else parent.leftIndent)
            prefix = "&#8226; " if blk.kind == "ul_li" else ""
            if blk.kind == "ol_li":
                ol_counts[blk.list_id] = ol_counts.get(blk.list_id, 0) + 1
                prefix = f"{ol_counts[blk.list_id]}. "
            story.extend([Paragraph(prefix + "".join(_pdf_run_markup(t, m) for t, m in blk.runs), style_cache[key]), Spacer(1, 6 if blk.kind in _HEADING_TAGS else 8)])
    if not story: story.append(Paragraph("", base_styles["Normal"]))
    doc.build(story)
    return buf.getvalue()
