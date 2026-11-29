from __future__ import annotations

import re
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.audit import AuditSentence, AuditTask
from app.models.document import Document
from app.services.chat_context import MAX_SENTENCE_CHARS, _document_sentences, select_relevant_indices

QA_TOP_SENTENCES = 8
SUMMARY_SENTENCES = 24
EXCERPT_CHARS = 200
_SUMMARY_RE = re.compile(r"\b(ringkas\w*|rangkum\w*|simpulkan|garis besar|isi (?:naskah|dokumen)|intisari|gambaran umum)\b", re.IGNORECASE)


def is_summary_request(question: str) -> bool:
    return bool(_SUMMARY_RE.search(question or ""))


def stratified_indices(total: int, count: int) -> list[int]:
    """Indeks tersebar merata sepanjang naskah (awal, tengah, akhir) untuk pertanyaan yang meminta gambaran umum."""
    if total <= count:
        return list(range(total))
    return sorted({int(i * total / count) for i in range(count)})


async def load_audited_records(db: AsyncSession, user_id, document_ids: list) -> dict[Any, dict[str, Any]]:
    """Kalimat hasil audit terakhir per naskah, lengkap dengan id kalimat dan id laporan untuk kutipan."""
    if not document_ids:
        return {}
    stmt = (
        select(AuditTask).options(selectinload(AuditTask.report))
        .where(AuditTask.document_id.in_(document_ids), AuditTask.user_id == user_id, AuditTask.status.in_(("SUCCESS", "COMPLETED")))
        .order_by(AuditTask.created_at.desc())
    )
    latest: dict[Any, AuditTask] = {}
    for task in (await db.execute(stmt)).scalars().all():
        latest.setdefault(task.document_id, task)
    out: dict[Any, dict[str, Any]] = {}
    for doc_id, task in latest.items():
        rows = (await db.execute(select(AuditSentence).where(AuditSentence.audit_task_id == task.id).order_by(AuditSentence.sentence_index))).scalars().all()
        records = [(s.id, txt[:MAX_SENTENCE_CHARS]) for s in rows if (txt := (s.current_text if s.is_modified else (s.current_text or s.sentence_text) or "").strip())]
        if records:
            out[doc_id] = {"report_id": task.report.id if task.report else None, "records": records}
    return out


def build_cited_context(docs: list[Document], question: str, audited: dict[Any, dict[str, Any]]) -> tuple[str, list[dict[str, Any]]]:
    """Kutipan bernomor [S#] dari tiap naskah beserta daftar kutipan yang bisa ditautkan ke ruang kerja."""
    broad = is_summary_request(question)
    blocks: list[str] = []
    citations: list[dict[str, Any]] = []
    for doc in docs:
        info = audited.get(getattr(doc, "id", None))
        entries = [(sid, txt) for sid, txt in info["records"]] if info else [(None, t) for t in _document_sentences(doc)]
        if not entries:
            continue
        texts = [t for _, t in entries]
        idxs = stratified_indices(len(texts), SUMMARY_SENTENCES) if broad else select_relevant_indices(question, texts, QA_TOP_SENTENCES)
        lines = []
        for i in idxs:
            key = f"S{len(citations) + 1}"
            sid, txt = entries[i]
            citations.append({
                "key": key, "document_id": str(doc.id), "document_title": doc.original_filename,
                "report_id": str(info["report_id"]) if info and info["report_id"] else None,
                "sentence_id": str(sid) if sid else None, "excerpt": txt[:EXCERPT_CHARS],
            })
            lines.append(f"[{key}] {txt}")
        blocks.append(f'Naskah "{doc.original_filename}" (kutipan bernomor):\n' + "\n".join(lines))
    return "\n\n".join(blocks), citations


def used_citations(answer: str, citations: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Hanya kutipan yang benar-benar dirujuk jawaban (penanda [S#]) yang disimpan dan ditampilkan."""
    used = set(re.findall(r"\[(S\d+)\]", answer or ""))
    return [c for c in citations if c["key"] in used]
