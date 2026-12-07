from __future__ import annotations

import re
from collections import Counter
from typing import Any

_CHAPTER_RE = re.compile(r"^BAB\s+[IVXLCDM0-9]+\b", re.IGNORECASE)


def _block_char_len(b: dict[str, Any]) -> int:
    if b.get("type") == "table":
        return sum(len(c.get("text") or "") for row in b.get("rows", []) for c in row)
    return len(b.get("text") or "")


def _estimate_lines(block: dict[str, Any]) -> float:
    """Memperkirakan jumlah baris visual A4 untuk paragraf, gambar, atau tabel."""
    if block.get("type") == "table":
        return max(2.0, len(block.get("rows") or []) * 1.6 + 1.0)
    text = block.get("text") or ""
    lines = max(1.0, len(text) / 82.0 + text.count("\n")) + 0.35
    imgs = sum(max(4.0, (img.get("heightPx") or 180) / 22.0) for img in (block.get("images") or []))
    return lines + imgs


def _is_empty_page_break(b: dict[str, Any]) -> bool:
    if b.get("type") == "table":
        return False
    st = b.get("style") or {}
    return bool(
        not (b.get("text") or "").strip()
        and not b.get("images")
        and not st.get("borderTop")
        and not st.get("borderBottom")
        and st.get("pageBreakAfter")
    )


def _is_chapter_heading(b: dict[str, Any]) -> bool:
    if b.get("type") == "table" or (b.get("style") or {}).get("hasTabLeader"):
        return False
    txt = (b.get("text") or "").strip()
    return len(txt) <= 120 and "\t" not in txt and "..." not in txt and bool(_CHAPTER_RE.match(txt))


def group_body_pages(
    body_blocks: list[dict[str, Any]],
    max_blocks: int = 45,
    max_chars: int = 3600,
    max_lines: float = 48.0,
) -> list[list[dict[str, Any]]]:
    """Mengelompokkan blok isi OOXML menjadi halaman A4 berdasarkan page break dan kapasitas baris/karakter."""
    pages: list[list[dict[str, Any]]] = []
    cur: list[dict[str, Any]] = []
    cur_chars = 0
    cur_lines = 0.0

    def _flush() -> None:
        nonlocal cur, cur_chars, cur_lines
        if cur:
            pages.append(cur)
            cur, cur_chars, cur_lines = [], 0, 0.0

    for b in body_blocks:
        st = b.get("style") or {}
        if (st.get("pageBreakBefore") or _is_chapter_heading(b)) and cur:
            _flush()
        if _is_empty_page_break(b):
            _flush()
            continue
        b_chars, b_lines = _block_char_len(b), _estimate_lines(b)
        if cur and (len(cur) >= max_blocks or cur_chars + b_chars > max_chars or cur_lines + b_lines > max_lines):
            _flush()
        cur.append(b)
        cur_chars += b_chars
        cur_lines += b_lines
        if st.get("pageBreakAfter"):
            _flush()
    _flush()
    return pages


def detect_default_font(body_blocks: list[dict[str, Any]]) -> str | None:
    """Menentukan font dominan dari blok isi yang memiliki teks."""
    counts = Counter(
        ff for b in body_blocks
        if (b.get("text") or "").strip() and (ff := (b.get("style") or {}).get("fontFamily"))
    )
    return counts.most_common(1)[0][0] if counts else None
