from __future__ import annotations

import re
from typing import Any


def ws_pattern(text: str) -> str | None:
    words = text.split()
    return r"\s+".join(re.escape(w) for w in words) if words else None


def _resolve_span(document_text: str, sentence: Any, orig_text: str) -> tuple[int, int] | None:
    sc = getattr(sentence, "start_char", None)
    ec = getattr(sentence, "end_char", None)
    if isinstance(sc, int) and isinstance(ec, int) and 0 <= sc < ec <= len(document_text):
        if document_text[sc:ec] == orig_text:
            return sc, ec
    idx = document_text.find(orig_text)
    if idx != -1:
        return idx, idx + len(orig_text)
    pat = ws_pattern(orig_text)
    if pat and (m := re.search(pat, document_text)):
        return m.start(), m.end()
    return None


def apply_modified_sentences(document_text: str, ordered: list[Any]) -> tuple[str, list[tuple[int, int, int]]]:
    """Terapkan revisi berdasarkan offset start_char menurun; kembalikan teks baru dan daftar delta."""
    edits: list[tuple[int, int, str]] = []
    for s in ordered:
        orig_text = getattr(s, "sentence_text", None) or ""
        new_text = getattr(s, "current_text", None)
        is_mod = bool(getattr(s, "is_modified", False))
        if not orig_text:
            continue
        is_delete = is_mod and new_text == ""
        is_replace = (is_mod or new_text != orig_text) and bool(new_text) and new_text != orig_text
        if not (is_delete or is_replace):
            continue
        span = _resolve_span(document_text, s, orig_text)
        if not span:
            continue
        start, end = span
        replacement = "" if is_delete else str(new_text)
        if is_delete and start > 0 and document_text[start - 1] == " ":
            start -= 1
        elif is_delete and end < len(document_text) and document_text[end] == " ":
            end += 1
        edits.append((start, end, replacement))

    # Terapkan dari offset terbesar ke terkecil agar offset sebelumnya tidak bergeser
    edits.sort(key=lambda e: e[0], reverse=True)
    updated = document_text
    deltas: list[tuple[int, int, int]] = []
    for start, end, replacement in edits:
        updated = updated[:start] + replacement + updated[end:]
        deltas.append((start, end, len(replacement) - (end - start)))
    return updated, deltas


def _find_snippet(document_text: str, snippet: str, approx_start: int) -> tuple[int, int]:
    search_from = max(0, approx_start - 40)
    idx = document_text.find(snippet, search_from)
    if idx == -1 and search_from > 0:
        idx = document_text.find(snippet)
    if idx != -1:
        return idx, len(snippet)
    pat = ws_pattern(snippet)
    if not pat:
        return -1, 0
    compiled = re.compile(pat)
    m = compiled.search(document_text, search_from) or (compiled.search(document_text) if search_from > 0 else None)
    return (m.start(), m.end() - m.start()) if m else (-1, 0)


def align_annotations(
    document_text: str, annotations: list[Any], ordered: list[Any], deltas: list[tuple[int, int, int]] | None = None
) -> list[Any]:
    sent_by_id = {str(getattr(s, "id")): s for s in ordered if getattr(s, "id", None) is not None}
    aligned: list[Any] = []
    for raw in annotations or []:
        if not isinstance(raw, dict):
            aligned.append(raw)
            continue
        item = dict(raw)
        orig_start = int(item.get("start") or 0)
        shift = sum(d for es, _, d in (deltas or []) if es < orig_start)
        approx_start = max(0, orig_start + shift)
        sent = sent_by_id.get(str(item["sentence_id"])) if item.get("sentence_id") else None
        sent_text = (getattr(sent, "current_text", None) or getattr(sent, "sentence_text", None)) if sent is not None else None
        snippet = item.get("text_snippet") or sent_text
        if snippet:
            idx, matched_len = _find_snippet(document_text, snippet, approx_start)
            if idx == -1 and sent_text and sent_text != snippet:
                idx, matched_len = _find_snippet(document_text, sent_text, approx_start)
            if idx != -1:
                s, e = idx, idx + matched_len
                while s > 0 and document_text[s - 1].isalnum():
                    s -= 1
                while e < len(document_text) and document_text[e].isalnum():
                    e += 1
                item["start"], item["end"] = s, e
        aligned.append(item)
    return aligned
