from __future__ import annotations

import re
from collections import Counter
from typing import Any

_DIGIT_RE = re.compile(r"\d+")


def _normalize_edge_line(line: str) -> str:
    stripped = _DIGIT_RE.sub(" ", line or "")
    cleaned = " ".join(stripped.split()).strip(" -_|/.,:;").lower()
    return cleaned if len(cleaned) >= 3 and any(c.isalpha() for c in cleaned) else ""


def strip_repeated_headers_footers(pages_text: list[str]) -> list[str]:
    """Menghapus header/footer berulang lintas halaman agar tidak mencemari kalimat."""
    if len(pages_text) < 3:
        return list(pages_text)

    threshold = max(3, int(len(pages_text) * 0.6))
    edge_counts: Counter[str] = Counter()
    page_lines: list[tuple[list[str], list[int]]] = []

    for page in pages_text:
        lines = (page or "").splitlines()
        non_empty = [idx for idx, ln in enumerate(lines) if ln.strip()]
        page_lines.append((lines, non_empty))
        if not non_empty:
            continue
        candidates = {
            _normalize_edge_line(lines[non_empty[0]]),
            _normalize_edge_line(lines[non_empty[-1]]),
        }
        for norm in candidates:
            if norm:
                edge_counts[norm] += 1

    repeated = {norm for norm, count in edge_counts.items() if count >= threshold}
    if not repeated:
        return list(pages_text)

    cleaned_pages: list[str] = []
    for lines, non_empty in page_lines:
        drop_indices: set[int] = set()
        if non_empty:
            first_idx, last_idx = non_empty[0], non_empty[-1]
            if _normalize_edge_line(lines[first_idx]) in repeated:
                drop_indices.add(first_idx)
            if _normalize_edge_line(lines[last_idx]) in repeated:
                drop_indices.add(last_idx)
        kept = [ln for idx, ln in enumerate(lines) if idx not in drop_indices]
        cleaned_pages.append("\n".join(kept).strip())
    return cleaned_pages


def format_pdf_page_with_tables(page: Any) -> str:
    """Mengekstrak teks halaman PDF serta baris tabel non-duplikat dengan pemisah ' | '."""
    base_text = (page.extract_text() or "").strip()
    base_cmp = " ".join(base_text.split()).lower()
    table_lines: list[str] = []
    try:
        tables = page.extract_tables() or []
    except Exception:  # noqa: BLE001
        tables = []

    for table in tables:
        if not table:
            continue
        for row in table:
            if not row:
                continue
            cells = [" ".join(str(c).split()) for c in row if c is not None and str(c).strip()]
            if not cells:
                continue
            row_pipe = " | ".join(cells)
            row_space = " ".join(cells).lower()
            if row_space not in base_cmp and row_pipe.lower() not in base_cmp:
                table_lines.append(row_pipe)

    if base_text and table_lines:
        return f"{base_text}\n" + "\n".join(table_lines)
    if table_lines:
        return "\n".join(table_lines)
    return base_text
