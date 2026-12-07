from __future__ import annotations

from typing import Any

SentenceMatchEntry = tuple[str, int, int, str, str]


def _norm_text(value: Any) -> str:
    return " ".join(str(value or "").split()).lower()


def build_sentence_match_index(sentences: Any) -> list[SentenceMatchEntry]:
    """Bangun indeks pencarian kalimat terurut berdasarkan start_char."""
    entries: list[SentenceMatchEntry] = []
    for s in sentences or []:
        sid = str(getattr(s, "id"))
        start_char = int(getattr(s, "start_char", 0) or 0)
        end_char = int(getattr(s, "end_char", 0) or 0)
        norm_cur = _norm_text(getattr(s, "current_text", None) or getattr(s, "sentence_text", None))
        norm_orig = _norm_text(getattr(s, "sentence_text", None))
        entries.append((sid, start_char, end_char, norm_cur, norm_orig))
    entries.sort(key=lambda t: t[1])
    return entries


def match_sentence_id(item: dict, index: list[SentenceMatchEntry]) -> str | None:
    """Cocokkan anotasi ke sentence_id terdekat menggunakan teks snippet lalu fallback ke rentang karakter."""
    start = int(item.get("start", 0) or 0)
    snip = _norm_text(item.get("text_snippet"))
    if snip:
        exact = [t for t in index if t[3] == snip or t[4] == snip]
        if exact:
            return min(exact, key=lambda t: abs(t[1] - start))[0]
        if len(snip) >= 12:
            partial = [
                t
                for t in index
                if (t[3] and (snip in t[3] or t[3] in snip)) or (t[4] and (snip in t[4] or t[4] in snip))
            ]
            if partial:
                return min(partial, key=lambda t: abs(t[1] - start))[0]
    return next((t[0] for t in index if t[1] <= start < max(t[2], t[1] + 1)), None)
