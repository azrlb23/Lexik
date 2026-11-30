from __future__ import annotations

import re

_SPLIT = re.compile(r"(?<=[.!?])(?:\s*\[+S\d+\]+(?:\([^)]*\))?)?\s*|(?<=[.!?])(?=[A-Z])|\n{2,}")
_STRIP_CITE = re.compile(r"\[+S\d+\]+(?:\([^)]*\))?")
_MIN_UNIT = 30


def collapse_repetition(text: str) -> str:
    """Buang kalimat atau paragraf duplikat akibat repetition loop LLM."""
    raw = (text or "").strip()
    if not raw:
        return ""
    units = [u.strip() for u in _SPLIT.split(raw) if u.strip()]
    seen: set[str] = set()
    kept: list[str] = []
    for unit in units:
        norm = _STRIP_CITE.sub("", unit)
        key = " ".join(norm.lower().split())
        if len(key) >= _MIN_UNIT and key in seen:
            continue
        if len(key) >= _MIN_UNIT:
            seen.add(key)
        kept.append(unit)
    return " ".join(kept) if kept else raw
