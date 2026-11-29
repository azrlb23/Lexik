from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import AuditReport, AuditSentence
from app.services.paraphrase_scope import resolve_paraphrase_scope_sentences
from app.services.paraphrase_validation import source_texts_for_sentence


async def load_scope_sources(db: AsyncSession, sentence: AuditSentence, mode: str) -> list[str]:
    """Teks sumber yang cocok pada kalimat (dan kalimat sekitarnya untuk mode paragraf atau halaman)."""
    report = (await db.execute(select(AuditReport).where(AuditReport.audit_task_id == sentence.audit_task_id))).scalar_one_or_none()
    if report is None or not report.heatmap_annotations:
        return []
    rows = list((await db.execute(select(AuditSentence).where(AuditSentence.audit_task_id == sentence.audit_task_id).order_by(AuditSentence.sentence_index.asc()))).scalars().all())
    scope = resolve_paraphrase_scope_sentences(rows, sentence, mode) or [sentence]
    texts: list[str] = []
    for s in scope:
        for t in source_texts_for_sentence(report.heatmap_annotations, s.id, int(s.start_char or 0)):
            if t not in texts:
                texts.append(t)
    return texts[:5]
