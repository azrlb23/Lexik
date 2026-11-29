from __future__ import annotations

from typing import Any

from app.models.audit import AuditReport
from app.services.report_revision_apply import align_annotations, apply_modified_sentences
from app.services.text_cache import get_or_extract_document_text

_HEADING_PREFIXES = ("bagian ", "tahap ", "bab ", "langkah ", "sub-cpmk")


def _read_original_document_text(report: AuditReport) -> str | None:
    task = getattr(report, "audit_task", None)
    doc = getattr(task, "document", None) if task else None
    stored = getattr(doc, "stored_filename", None) if doc else None
    if not doc or not stored:
        return None
    return get_or_extract_document_text(getattr(doc, "id", None), stored, getattr(doc, "mime_type", None))


def _reconstruct_from_sentences(ordered: list[Any]) -> str | None:
    parts: list[str] = []
    prev: Any = None
    for s in ordered:
        if getattr(s, "is_modified", False) and (getattr(s, "current_text", None) or "") == "":
            continue
        text = (getattr(s, "sentence_text", None) or getattr(s, "current_text", None) or "").strip()
        if not text:
            continue
        if prev is not None:
            gap = int(getattr(s, "start_char", 0) or 0) - int(getattr(prev, "end_char", 0) or 0)
            if gap > 2:
                parts.append("\n\n")
            elif gap == 2 or text.lower().startswith(_HEADING_PREFIXES):
                parts.append("\n")
            else:
                parts.append(" ")
        parts.append(text)
        prev = s
    joined = "".join(parts).strip()
    return joined or None


def build_structured_report_view(
    report: AuditReport,
    annotations: list,
    sentences: list,
) -> tuple[str | None, list]:
    """Menyusun teks laporan terstruktur serta menyelaraskan koordinat sorotan."""
    ordered = sorted(sentences or [], key=lambda s: int(getattr(s, "sentence_index", 0) or 0))
    document_text = _read_original_document_text(report)
    if not document_text:
        document_text = _reconstruct_from_sentences(ordered)
    if not document_text:
        return None, list(annotations or [])
    document_text, deltas = apply_modified_sentences(document_text, ordered)
    aligned = align_annotations(document_text, annotations, ordered, deltas=deltas)
    return document_text, aligned
