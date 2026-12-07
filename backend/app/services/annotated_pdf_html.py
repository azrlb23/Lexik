from __future__ import annotations

import io
import re
from typing import Any
from xml.sax.saxutils import escape

from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from app.services.html_export_assets import build_pdf_image, build_pdf_table
from app.services.html_export_blocks import parse_export_blocks

_PDF_ALIGN = {"left": TA_LEFT, "center": TA_CENTER, "right": TA_RIGHT, "justify": TA_JUSTIFY}
_HEADING_TAGS = frozenset({"h1", "h2", "h3"})
_PDF_BASE = {"h1": "Heading1", "h2": "Heading2", "h3": "Heading3"}


def _pdf_run_markup(text: str, marks: frozenset[str], hex_color: str | None = None) -> str:
    if text == "\n": return "<br/>"
    chunk = escape(text)
    for tag in ("u", "i", "b"):
        if tag in marks: chunk = f"<{tag}>{chunk}</{tag}>"
    return f'<font backColor="{hex_color}">{chunk}</font>' if hex_color else chunk


def _find_block_spans(plain: str, annotations: list[dict[str, Any]], color_fn: Any) -> list[tuple[int, int, str]]:
    raw_spans: list[tuple[int, int, str]] = []
    for anno in annotations or []:
        if not isinstance(anno, dict): continue
        snippet = str(anno.get("text_snippet") or "").strip()
        if not snippet: continue
        if (idx := plain.find(snippet)) != -1: raw_spans.append((idx, idx + len(snippet), color_fn(anno)))
        elif (words := snippet.split()) and (m := re.search(r"\s+".join(re.escape(w) for w in words), plain)):
            raw_spans.append((m.start(), m.end(), color_fn(anno)))
    merged, cursor = [], 0
    for lo, hi, color in sorted(raw_spans, key=lambda item: (item[0], item[1])):
        if (lo := max(lo, cursor)) < hi:
            merged.append((lo, hi, color))
            cursor = hi
    return merged


def _markup_runs(runs: list[tuple[str, frozenset[str]]], annotations: list[dict[str, Any]], color_fn: Any) -> str:
    plain = "".join(t for t, _ in runs)
    spans = _find_block_spans(plain, annotations, color_fn)
    if not spans: return "".join(_pdf_run_markup(t, m) for t, m in runs)
    parts, pos, s_idx = [], 0, 0
    for text, marks in runs:
        run_end = pos + len(text)
        if text == "\n": parts.append("<br/>")
        else:
            cur = pos
            while cur < run_end:
                while s_idx < len(spans) and spans[s_idx][1] <= cur: s_idx += 1
                in_span = s_idx < len(spans) and spans[s_idx][0] <= cur < spans[s_idx][1]
                hi = min(run_end, spans[s_idx][1] if in_span else (spans[s_idx][0] if s_idx < len(spans) else run_end))
                parts.append(_pdf_run_markup(plain[cur:hi], marks, spans[s_idx][2] if in_span else None))
                cur = hi
        pos = run_end
    return "".join(parts)


def render_annotated_html_pdf(doc_html: str, annotations: list[dict[str, Any]], color_fn: Any, drawer: Any) -> bytes:
    """Merender HTML terformat dengan gambar, tabel, dan sorotan anotasi ke PDF A4."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=48, leftMargin=48, topMargin=48, bottomMargin=48)
    base_styles, style_cache, ol_counts, story = getSampleStyleSheet(), {}, {}, []
    body_style = ParagraphStyle("AnnotatedBody", parent=base_styles["Normal"], leading=16)
    for blk in parse_export_blocks(doc_html):
        if blk.kind == "table":
            if tbl := build_pdf_table(blk.rows, body_style, _pdf_run_markup): story.extend([tbl, Spacer(1, 8)])
        elif blk.kind == "img":
            if img := build_pdf_image(blk.src): story.extend([img, Spacer(1, 8)])
        else:
            base_name, is_li = _PDF_BASE.get(blk.kind, "Normal"), blk.kind in ("ul_li", "ol_li")
            key = (base_name, blk.align, is_li)
            if key not in style_cache:
                parent = body_style if base_name == "Normal" else base_styles[base_name]
                style_cache[key] = ParagraphStyle(f"{base_name}_{blk.align or 'd'}_{int(is_li)}", parent=parent, alignment=_PDF_ALIGN.get(blk.align or "", parent.alignment), leftIndent=16 if is_li else parent.leftIndent)
            prefix = "&#8226; " if blk.kind == "ul_li" else ""
            if blk.kind == "ol_li":
                ol_counts[blk.list_id] = ol_counts.get(blk.list_id, 0) + 1
                prefix = f"{ol_counts[blk.list_id]}. "
            story.extend([Paragraph(prefix + _markup_runs(blk.runs, annotations, color_fn), style_cache[key]), Spacer(1, 6 if blk.kind in _HEADING_TAGS else 8)])
    if not story: story.append(Paragraph("", body_style))
    doc.build(story, onFirstPage=drawer, onLaterPages=drawer)
    return buf.getvalue()
