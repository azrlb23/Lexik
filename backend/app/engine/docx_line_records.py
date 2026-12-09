"""Ekstraksi DOCX dengan sinyal format per baris (ukuran, tebal, baris tabel)."""
from __future__ import annotations

import logging
from typing import Any

from app.engine.docx_extra_extractor import extract_docx_notes, extract_paragraph_full_text
from app.engine.section_lines import (
    LineFeatures,
    StructuredText,
    attach_features,
    nonblank_lines,
)

logger = logging.getLogger(__name__)


def _style_value(style: Any, attr: str) -> Any:
    """Telusuri rantai gaya sampai nilai font ditemukan."""
    while style is not None:
        nilai = getattr(style.font, attr)
        if nilai is not None:
            return nilai
        style = style.base_style
    return None


def _is_heading_style(style: Any) -> bool:
    nama = (getattr(style, "name", "") or "").lower()
    return nama.startswith("heading") or nama == "title"


def _paragraph_signals(paragraph: Any) -> tuple[float | None, bool]:
    run = next((r for r in paragraph.runs if r.text.strip()), None)
    style = paragraph.style
    size = run.font.size if run is not None else None
    if size is None:
        size = _style_value(style, "size")
    bold = run.bold if run is not None else None
    if bold is None:
        bold = _style_value(style, "bold")
    return (size.pt if size is not None else None), bool(bold) or _is_heading_style(style)


def docx_structured_text(file_path: str) -> StructuredText | None:
    """Mengembalikan None bila DOCX gagal dibaca atau kosong (pemanggil memakai cadangan)."""
    try:
        import docx
        from docx.table import Table
        from docx.text.paragraph import Paragraph

        doc = docx.Document(file_path)
        parts: list[str] = []
        feats: list[LineFeatures] = []

        def tambah(teks: str, feat: LineFeatures) -> None:
            parts.append(teks)
            feats.extend([feat] * len(nonblank_lines(teks)))

        for child in doc.element.body:
            tag = child.tag.rsplit("}", 1)[-1]
            if tag == "p":
                txt = extract_paragraph_full_text(child)
                if txt:
                    size, bold = _paragraph_signals(Paragraph(child, doc))
                    tambah(txt, LineFeatures(size, bold))
            elif tag == "tbl":
                for row in Table(child, doc).rows:
                    cells = [c.text.strip() for c in row.cells if c.text and c.text.strip()]
                    if cells:
                        tambah(" | ".join(cells), LineFeatures(is_table_row=True))
        notes = extract_docx_notes(file_path)
        if notes:
            tambah("Catatan Kaki\n" + "\n".join(notes), LineFeatures())
        if not parts:
            return None
        return attach_features("\n\n".join(parts), feats)
    except Exception as docx_err:  # noqa: BLE001
        logger.debug("DOCX extraction skipped: %s", docx_err)
        return None
