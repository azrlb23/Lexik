from __future__ import annotations

from typing import Any

from fastapi import HTTPException, status

from app.models.audit import AuditReport


def enforce_report_source_access(
    report: AuditReport, title: str | None, corpus_doc_id: str | None, source_url: str | None
) -> None:
    ids: set[str] = set()
    titles: set[str] = set()
    for item in [*(report.heatmap_annotations or []), *(report.matched_sources or [])]:
        if not isinstance(item, dict):
            continue
        for k in ("corpus_doc_id", "source_chunk_id", "doc_id"):
            if item.get(k):
                ids.add(str(item[k]))
        for k in ("source_title", "title"):
            if item.get(k):
                titles.add(str(item[k]).strip().lower())
    if corpus_doc_id and str(corpus_doc_id) not in ids:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sumber korpus tidak ditemukan pada laporan ini.")
    if title and not source_url and not corpus_doc_id and title.strip().lower() not in titles:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sumber tidak ditemukan pada laporan ini.")


def truncate_corpus_window(full_text: str, matches: list[dict[str, Any]], max_chars: int = 1500) -> str:
    if len(full_text) <= max_chars:
        return full_text
    for m in matches:
        snip = (m.get("matched_source_text") or m.get("text_snippet") or "").strip()
        if snip:
            idx = full_text.lower().find(snip[:60].lower())
            if idx != -1:
                start = max(0, idx - max_chars // 3)
                end = min(len(full_text), start + max_chars)
                prefix = "... " if start > 0 else ""
                suffix = " ..." if end < len(full_text) else ""
                return f"{prefix}{full_text[start:end].strip()}{suffix}"
    return full_text[:max_chars].strip() + " ..."
