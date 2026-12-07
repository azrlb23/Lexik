from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from docx.shared import Inches
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Image as RLImage, Paragraph, Table, TableStyle

from app.core.config import settings

_ASSET_PATH_RE = re.compile(r"^/api/v1/reports/([^/]+)/assets/([^/?]+)(?:\?.*)?$")


def resolve_asset_path(src: str) -> Path | None:
    """Memetakan URL aset laporan ke berkas lokal yang aman di UPLOAD_DIR."""
    if not (m := _ASSET_PATH_RE.match((src or "").strip())): return None
    rid, fname = Path(m.group(1)).name, Path(m.group(2)).name
    if not rid or not fname or rid != m.group(1) or fname != m.group(2): return None
    base = (Path(settings.UPLOAD_DIR) / f"{rid}_assets").resolve()
    target = (base / fname).resolve()
    return target if target.is_relative_to(base) and target.is_file() else None

def add_docx_image(doc: Any, src: str) -> None:
    """Menyisipkan gambar aset ke dokumen DOCX bila tersedia."""
    if path := resolve_asset_path(src):
        try: doc.add_picture(str(path), width=Inches(5.2))
        except Exception: return  # noqa: BLE001

def build_pdf_image(src: str, max_width: float = 460.0, max_height: float = 620.0) -> RLImage | None:
    """Membangun flowable Image ReportLab berskala proporsional hingga lebar max_width."""
    if (path := resolve_asset_path(src)) is None: return None
    try:
        with PILImage.open(path) as im: w, h = im.size
        if w <= 0 or h <= 0: return None
        scale = min(max_width / w, max_height / h, 1.0)
        return RLImage(str(path), width=w * scale, height=h * scale)
    except Exception: return None  # noqa: BLE001

def add_docx_table(doc: Any, rows: list[list[tuple[bool, list[tuple[str, frozenset[str]]]]]]) -> None:
    """Menambahkan tabel bergaris Table Grid ke dokumen DOCX."""
    ncols = max((len(r) for r in rows), default=0)
    if not rows or ncols == 0: return
    tbl = doc.add_table(rows=len(rows), cols=ncols)
    tbl.style = "Table Grid"
    for r_idx, row in enumerate(rows):
        for c_idx, (is_hdr, runs) in enumerate(row):
            para = tbl.cell(r_idx, c_idx).paragraphs[0]
            for text, marks in runs:
                if text == "\n": para.add_run().add_break()
                else:
                    r = para.add_run(text)
                    r.bold, r.italic, r.underline = (is_hdr or "b" in marks), ("i" in marks), ("u" in marks)


def build_pdf_table(rows: list[list[tuple[bool, list[tuple[str, frozenset[str]]]]]], style: ParagraphStyle, markup_fn: Any) -> Table | None:
    """Membangun ReportLab Table dengan gaya GRID dan sel Paragraph."""
    ncols = max((len(r) for r in rows), default=0)
    if not rows or ncols == 0: return None
    data = [[Paragraph(("<b>" + "".join(markup_fn(t, m) for t, m in c[1]) + "</b>") if c[0] else "".join(markup_fn(t, m) for t, m in c[1]), style) for c in row] + [Paragraph("", style)] * (ncols - len(row)) for row in rows]
    tbl = Table(data, colWidths=[499.0 / ncols] * ncols)
    cmds = [("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
    if any(c[0] for c in rows[0]): cmds.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F5F9")))
    tbl.setStyle(TableStyle(cmds))
    return tbl
