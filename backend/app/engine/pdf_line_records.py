"""Ekstraksi PDF dengan sinyal format per baris, dicocokkan ke teks akhir secara berurutan."""
from __future__ import annotations

import logging
import re
from collections import Counter
from typing import Any

from app.engine.pdf_text_cleaner import format_pdf_page_with_tables, strip_repeated_headers_footers
from app.engine.section_lines import LineFeatures, StructuredText, attach_features, nonblank_lines

logger = logging.getLogger(__name__)

_BOLD_FONT = re.compile(r"bold|black|heavy", re.IGNORECASE)
_LINE_TOLERANCE = 3.0
_WordLine = tuple[str, float, bool, bool]  # kunci teks, ukuran, tebal, di dalam tabel


def _key(text: str) -> str:
    return "".join(text.split())


def _summarize(words: list[dict[str, Any]], boxes: list[tuple]) -> _WordLine:
    teks = " ".join(w["text"] for w in words)
    sizes = Counter(round(float(w.get("size") or 0), 1) for w in words)
    tebal = all(_BOLD_FONT.search(str(w.get("fontname") or "")) for w in words)
    top = words[0]["top"]
    di_tabel = any(b[1] - _LINE_TOLERANCE <= top <= b[3] for b in boxes)
    return _key(teks), sizes.most_common(1)[0][0], tebal, di_tabel


def _page_word_lines(page: Any) -> list[_WordLine]:
    """Kelompokkan kata halaman menjadi baris berdasarkan posisi vertikal."""
    try:
        words = page.extract_words(extra_attrs=["size", "fontname"])
    except Exception as err:  # noqa: BLE001
        logger.debug("Word extraction skipped: %s", err)
        return []
    # Tabel tanpa garis tidak terdeteksi find_tables, jadi barisnya tidak bertanda.
    try:
        boxes = [t.bbox for t in page.find_tables()]
    except Exception:  # noqa: BLE001
        boxes = []
    groups: list[list[dict[str, Any]]] = []
    for w in sorted(words, key=lambda w: (w["top"], w["x0"])):
        if groups and abs(w["top"] - groups[-1][0]["top"]) <= _LINE_TOLERANCE:
            groups[-1].append(w)
        else:
            groups.append([w])
    return [_summarize(sorted(g, key=lambda w: w["x0"]), boxes) for g in groups]


def _align_page(page_text: str, word_lines: list[_WordLine], page_no: int) -> list[LineFeatures]:
    """Cocokkan baris teks akhir ke baris kata; yang tak cocok tetap size=None."""
    feats: list[LineFeatures] = []
    pos = 0
    for line in nonblank_lines(page_text):
        if " | " in line:
            feats.append(LineFeatures(is_table_row=True, page=page_no))
            continue
        key = _key(line)
        hit = next((k for k in range(pos, len(word_lines)) if word_lines[k][0] == key), None)
        if hit is None:
            feats.append(LineFeatures(page=page_no))
            continue
        pos = hit + 1
        _, size, bold, di_tabel = word_lines[hit]
        feats.append(LineFeatures(size, bold, di_tabel, page_no))
    return feats


def pdf_structured_text(file_path: str) -> StructuredText | None:
    """Mengembalikan None bila PDF tak berisi teks atau gagal dibaca."""
    try:
        import pdfplumber

        with pdfplumber.open(file_path) as pdf:
            raw_pages = [format_pdf_page_with_tables(page) for page in pdf.pages]
            word_lines = [_page_word_lines(page) for page in pdf.pages]
        cleaned = strip_repeated_headers_footers(raw_pages)
        kept = [(i, p) for i, p in enumerate(cleaned) if p.strip()]
        if not kept:
            return None
        feats: list[LineFeatures] = []
        for i, page_text in kept:
            feats.extend(_align_page(page_text, word_lines[i], i + 1))
        return attach_features("\n\n".join(p for _, p in kept), feats)
    except Exception as pdf_err:  # noqa: BLE001
        logger.debug("PDF extraction skipped: %s", pdf_err)
        return None
