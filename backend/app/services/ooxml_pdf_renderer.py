from __future__ import annotations

import io
import re
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import HRFlowable, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.services.annotated_pdf_html import _find_block_spans
from app.services.html_export_assets import build_pdf_image
from app.services.ooxml_block_indexer import index_docx_blocks
from app.services.ooxml_page_grouper import _is_chapter_heading, _is_empty_page_break, detect_default_font

_HEX_MAP = {"RESOLVED_GREEN": "#DCFCE7", "RED": "#FEE2E2", "T1": "#FEE2E2", "ORANGE": "#FFEDD5", "T2": "#FFEDD5"}
_SERIF_RE = re.compile(r"times|georgia|cambria|garamond|serif", re.IGNORECASE)
_MONO_RE = re.compile(r"consolas|courier|mono", re.IGNORECASE)
_HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
_ALIGN_MAP = {"left": TA_LEFT, "center": TA_CENTER, "right": TA_RIGHT, "justify": TA_JUSTIFY}
_IMG_ALIGN = {"center": "CENTER", "right": "RIGHT"}
_USABLE_W = 451.0


def _highlight_hex(anno: dict[str, Any]) -> str:
    return _HEX_MAP.get(str(anno.get("color") or anno.get("match_type") or anno.get("tier") or "").upper(), "#FEF9C3")

def _safe_hex(val: Any) -> str | None:
    return s if _HEX_RE.match(s := str(val or "").strip()) else None

def _resolve_font(family: str | None, default_font: str | None, bold: bool = False, italic: bool = False) -> str:
    name = family or default_font or ""
    if _SERIF_RE.search(name):
        base, it_sfx = "Times", "Italic"
        if not bold and not italic: return "Times-Roman"
    elif _MONO_RE.search(name): base, it_sfx = "Courier", "Oblique"
    else: base, it_sfx = "Helvetica", "Oblique"
    if bold and italic: return f"{base}-Bold{it_sfx}"
    return f"{base}-Bold" if bold else (f"{base}-{it_sfx}" if italic else base)

def _fmt_seg(seg: str, tab_rep: str) -> str: return escape(seg).replace("\n", "<br/>").replace("\t", tab_rep)

def _markup_text(text: str, annotations: list[dict[str, Any]] | None, has_leader: bool, prefix: str = "") -> str:
    tab_rep = "\u00a0\u00a0\u00a0\u00a0"
    if has_leader and "\t" in text:
        tab_at = text.rfind("\t")
        dots = "." * max(4, min(56, 66 - len(prefix) - len(text[:tab_at]) - len(text[tab_at + 1 :].strip())))
        tab_rep = f" {dots} "
    pfx = f"{escape(prefix)} " if prefix and not prefix.endswith(" ") else escape(prefix)
    spans = _find_block_spans(text, annotations, _highlight_hex) if annotations else []
    if not spans: return pfx + _fmt_seg(text, tab_rep)
    parts, cur = [pfx] if pfx else [], 0
    for lo, hi, hex_color in spans:
        if lo > cur: parts.append(_fmt_seg(text[cur:lo], tab_rep))
        parts.append(f'<font backColor="{hex_color}">{_fmt_seg(text[lo:hi], tab_rep)}</font>')
        cur = hi
    if cur < len(text): parts.append(_fmt_seg(text[cur:], tab_rep))
    return "".join(parts)

def _build_table(block: dict[str, Any], default_font: str | None, annotations: list[dict[str, Any]] | None) -> Table | None:
    rows, col_pct = block.get("rows") or [], block.get("colWidthsPct") or []
    ncols = max(len(col_pct), max((sum(max(1, int(c.get("colspan") or 1)) for c in r) for r in rows), default=0))
    if not rows or ncols <= 0: return None
    tot_pct = sum(float(w) for w in col_pct) if len(col_pct) == ncols else 0.0
    col_widths = [_USABLE_W * (float(w) / tot_pct) for w in col_pct] if tot_pct > 0 else [_USABLE_W / ncols] * ncols
    cmds: list[Any] = [("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
    data: list[list[Any]] = []
    for r_idx, row in enumerate(rows):
        cells, c_idx = [], 0
        for cell in row:
            cspan = max(1, int(cell.get("colspan") or 1))
            t_style = ParagraphStyle("OoxmlTC", fontName=_resolve_font(None, default_font, bold=bool(cell.get("isHeader"))), fontSize=9.5, leading=12.5, textColor=colors.HexColor("#14111C"))
            cells.append(Paragraph(_markup_text(str(cell.get("text") or ""), annotations, False), t_style))
            if bg := _safe_hex(cell.get("bgHex")): cmds.append(("BACKGROUND", (c_idx, r_idx), (c_idx + cspan - 1, r_idx), colors.HexColor(bg)))
            if cspan > 1:
                cmds.append(("SPAN", (c_idx, r_idx), (c_idx + cspan - 1, r_idx)))
                cells.extend([""] * (cspan - 1))
            c_idx += cspan
        data.append((cells + [""] * ncols)[:ncols])
    tbl = Table(data, colWidths=col_widths, repeatRows=1) if len(data) > 1 else Table(data, colWidths=col_widths)
    tbl.setStyle(TableStyle(cmds))
    return tbl

def _append_paragraph(story: list[Any], block: dict[str, Any], default_font: str | None, annotations: list[dict[str, Any]] | None, is_cover: bool = False) -> None:
    st = block.get("style") or {}
    if st.get("borderTop"): story.append(HRFlowable(width="100%", thickness=2.5, color=colors.HexColor("#14111C"), spaceBefore=4, spaceAfter=6))
    font_size, left_ind = float(st.get("fontSizePt") or 11.5), float(st.get("marginLeftPt") or 0.0)
    p_style = ParagraphStyle(
        "OoxmlP", fontName=_resolve_font(st.get("fontFamily"), default_font, st.get("fontWeight") == "700", st.get("fontStyle") == "italic"),
        fontSize=font_size, leading=max(font_size, font_size * float(st.get("lineHeight") or 1.25)), alignment=_ALIGN_MAP.get(st.get("textAlign") or "", TA_LEFT),
        leftIndent=left_ind, rightIndent=float(st.get("marginRightPt") or 0.0), firstLineIndent=max(-left_ind, float(st.get("textIndentPt") or 0.0)),
        spaceBefore=float(st.get("marginTopPt") or 0.0), spaceAfter=float(st["marginBottomPt"]) if st.get("marginBottomPt") is not None else 4.0,
        textColor=colors.HexColor(_safe_hex(st.get("color")) or "#14111C"),
    )
    text, prefix = str(block.get("text") or ""), str(st.get("listPrefix") or "")
    if st.get("hasTabLeader") and "\t" in text:
        left_txt, right_txt = text.rsplit("\t", 1)
        right_style = ParagraphStyle("OoxmlTOCR", parent=p_style, alignment=TA_RIGHT, leftIndent=0, rightIndent=0, firstLineIndent=0)
        tbl = Table([[Paragraph(_markup_text(left_txt, annotations, False, prefix), p_style), Paragraph(escape(right_txt.strip()), right_style)]], colWidths=[_USABLE_W - 38, 38])
        tbl.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "BOTTOM"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 2), ("LINEBELOW", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1"), 1, (1, 2))]))
        story.append(tbl)
    elif text or prefix: story.append(Paragraph(_markup_text(text, annotations, bool(st.get("hasTabLeader")), prefix), p_style))
    elif not block.get("images") and not st.get("borderTop") and not st.get("borderBottom"): story.append(Spacer(1, 2 if is_cover else 6))
    if st.get("borderBottom"): story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#14111C"), spaceBefore=4, spaceAfter=6))
    for img_meta in block.get("images") or []:
        if img := build_pdf_image(str(img_meta.get("src") or ""), max_width=_USABLE_W, max_height=300.0 if is_cover else 620.0):
            img.hAlign = _IMG_ALIGN.get(st.get("textAlign") or "", "LEFT")
            story.extend([img, Spacer(1, 2 if is_cover else 6)])

def _draw_preview_chrome(title: str):
    clean_title = (title or "Naskah").strip()[:72]
    def _draw(canvas: Any, doc: Any) -> None:
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#64748B"))
        canvas.drawString(72, A4[1] - 32, f"VeriText AI - Pratinjau PDF | {clean_title}")
        canvas.drawRightString(A4[0] - 72, 28, f"Halaman {doc.page}")
        canvas.restoreState()
    return _draw

def render_ooxml_blocks_pdf(docx_path: Path, report_id: Any, title: str, annotations: list[dict[str, Any]] | None = None) -> bytes:
    """Merender blok OOXML dari DOCX ke PDF A4 dengan tipografi, tabel, gambar, dan sorotan."""
    body_blocks = [b for b in index_docx_blocks(docx_path, report_id) if b.get("section") not in ("header", "footer") and not str(b.get("block_id") or "").startswith(("hdr:", "ftr:"))]
    default_font, buf = detect_default_font(body_blocks), io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=72, rightMargin=72, topMargin=48, bottomMargin=48)
    story: list[Any] = []
    explicit_page_idx, pending_break, has_content = 0, False, False
    for blk in body_blocks:
        st = blk.get("style") or {}
        if _is_empty_page_break(blk):
            pending_break = pending_break or has_content
            continue
        if st.get("pageBreakBefore") or _is_chapter_heading(blk): pending_break = pending_break or has_content
        tbl = _build_table(blk, default_font, annotations) if blk.get("type") == "table" else None
        if blk.get("type") == "table" and tbl is None: continue
        if pending_break:
            story.append(PageBreak())
            explicit_page_idx, has_content, pending_break = explicit_page_idx + 1, False, False
        prev_len = len(story)
        story.extend([tbl, Spacer(1, 6)]) if tbl is not None else _append_paragraph(story, blk, default_font, annotations, is_cover=(explicit_page_idx == 0))
        has_content = has_content or len(story) > prev_len
        if st.get("pageBreakAfter"): pending_break = pending_break or has_content
    if not story: story.append(Paragraph("", ParagraphStyle("Empty", fontName=_resolve_font(None, default_font), fontSize=11.5, leading=14)))
    drawer = _draw_preview_chrome(title) if annotations is not None else None
    doc.build(story, onFirstPage=drawer, onLaterPages=drawer) if drawer else doc.build(story)
    return buf.getvalue()
