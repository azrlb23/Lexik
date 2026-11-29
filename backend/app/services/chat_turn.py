from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import AuditSentence, AuditTask
from app.services.chat_audit_context import load_audit_reports_context
from app.services.chat_cited_context import build_cited_context, load_audited_records
from app.services.chat_context import load_focus_sentence_context
from app.services.chat_highlights import build_highlight_answer
from app.services.report_view_helper import attach_sentence_ids


async def build_turn_context(
    db: AsyncSession, user_id, docs: list, question: str, sentence_id,
    history: list[tuple[str, str]] | None = None, followup: str = "",
) -> tuple[str, list[dict[str, Any]]]:
    """Konteks satu giliran: kalimat yang dirujuk, kalimat fokus, ringkasan laporan audit, dan kutipan bernomor [S#]."""
    focus = await load_focus_sentence_context(db, user_id, sentence_id) if sentence_id else ""
    report_ctx = await load_audit_reports_context(db, user_id, docs) if docs else ""
    audited = await load_audited_records(db, user_id, [d.id for d in docs])
    cited, citations = await build_cited_context(db, docs, question, audited, history)
    return "\n\n".join(p for p in (followup, focus, report_ctx, cited) if p), citations


async def build_highlight_turn(db: AsyncSession, user_id, docs: list) -> tuple[str, list[dict[str, Any]]]:
    """Daftar sorotan semua naskah terlampir (maksimal 3), dibuat dari laporan audit terakhir tanpa AI."""
    parts: list[str] = []
    citations: list[dict[str, Any]] = []
    for doc in docs:
        task = (await db.execute(
            select(AuditTask).where(AuditTask.document_id == doc.id, AuditTask.user_id == user_id, AuditTask.status == "SUCCESS")
            .order_by(AuditTask.created_at.desc()).limit(1)
        )).scalar_one_or_none()
        report = await _report_of(db, task)
        if report is None:
            parts.append(f'Naskah "{doc.original_filename}" belum punya hasil pemeriksaan. Jalankan pemeriksaan dulu agar ada bagian yang disorot.')
            continue
        sentences = (await db.execute(select(AuditSentence).where(AuditSentence.audit_task_id == task.id))).scalars().all()
        annos = attach_sentence_ids([a for a in (report.heatmap_annotations or []) if isinstance(a, dict)], sentences)
        text, cites = build_highlight_answer(doc.original_filename, report.id, annos)
        offset = len(citations)
        for c in cites:
            c["key"] = f"H{int(c['key'][1:]) + offset}"
            c["document_id"] = str(doc.id)
        text = _renumber(text, offset)
        parts.append(text)
        citations.extend(cites)
    return "\n\n".join(parts), citations


async def _report_of(db: AsyncSession, task):
    if task is None:
        return None
    from app.models.audit import AuditReport

    return (await db.execute(select(AuditReport).where(AuditReport.audit_task_id == task.id))).scalar_one_or_none()


def _renumber(text: str, offset: int) -> str:
    if not offset:
        return text
    import re

    return re.sub(r"\[H(\d+)\]", lambda m: f"[H{int(m.group(1)) + offset}]", text)
