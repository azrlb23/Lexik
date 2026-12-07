from __future__ import annotations

from pathlib import Path
from typing import Any

import fitz

_COLOR_MAP: dict[str, tuple[float, float, float]] = {
    "RESOLVED_GREEN": (0.73, 0.96, 0.82),
    "RED": (1.0, 0.78, 0.78),
    "T1": (1.0, 0.78, 0.78),
    "ORANGE": (1.0, 0.87, 0.73),
    "T2": (1.0, 0.87, 0.73),
    "YELLOW": (1.0, 0.95, 0.65),
    "T3": (1.0, 0.95, 0.65),
}
_DEFAULT_RGB = (1.0, 0.95, 0.65)
_MIN_SNIPPET_LEN = 8


def _resolve_rgb(anno: dict[str, Any]) -> tuple[float, float, float] | None:
    tag = str(anno.get("color") or anno.get("match_type") or anno.get("tier") or "").upper()
    if tag == "NONE":
        return None
    return _COLOR_MAP.get(tag, _DEFAULT_RGB)


def _snippet_candidates(raw_snippet: Any) -> list[str]:
    clean = " ".join(str(raw_snippet or "").split())
    if len(clean) < _MIN_SNIPPET_LEN:
        return []
    cands = [clean]
    if len(clean) > 90:
        cands.append(clean[:90])
    if len(clean) > 60:
        cands.append(clean[:60])
    return cands


def _find_page_quads(page: Any, candidates: list[str]) -> list[Any]:
    for chunk in candidates:
        quads = page.search_for(chunk, quads=True)
        if quads:
            return list(quads)
    return []


def annotate_native_pdf_bytes(pdf_path: Path, annotations: list[dict[str, Any]]) -> bytes:
    """Menambahkan anotasi sorotan asli PyMuPDF langsung di atas PDF tanpa mengubah tata letak."""
    doc = fitz.open(str(pdf_path))
    try:
        for anno in annotations or []:
            if not isinstance(anno, dict):
                continue
            rgb = _resolve_rgb(anno)
            if rgb is None:
                continue
            candidates = _snippet_candidates(anno.get("text_snippet"))
            if not candidates:
                continue
            for page in doc:
                quads = _find_page_quads(page, candidates)
                if not quads:
                    continue
                annot = page.add_highlight_annot(quads)
                annot.set_colors(stroke=rgb)
                annot.set_opacity(0.45)
                annot.update()
                break
        return doc.tobytes(garbage=3, deflate=True)
    finally:
        doc.close()
