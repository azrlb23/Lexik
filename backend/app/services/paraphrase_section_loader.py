"""Pemuat konteks bagian dan pemeriksa penolakan untuk parafrase."""
from __future__ import annotations

import asyncio
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.engine.section_detector import SectionMap, label_at
from app.models.audit import AuditSentence, AuditTask
from app.models.document import Document
from app.services.paraphrase_context import ParaphraseContext, build_context
from app.services.paraphrase_scope import resolve_paraphrase_scope_sentences
from app.services.section_map_store import get_or_build_section_map
from app.services.section_profiles import profile_for
from app.services.text_cache import get_or_extract_document_text


def _find_refusal(smap: SectionMap, positions: list[int]) -> str | None:
    for pos in positions:
        sec_type, _ = label_at(smap, pos)
        refuse_msg = profile_for(sec_type).refuse_message
        if refuse_msg:
            return refuse_msg
    return None


async def _resolve_scope_bounds(
    db: AsyncSession, sentence: AuditSentence, mode: str
) -> tuple[int, int, list[int]]:
    target_start = int(sentence.start_char or 0)
    target_end = int(sentence.end_char or 0)
    if (mode or "SENTENCE").strip().upper() != "PARAGRAPH":
        return target_start, target_end, [target_start]

    stmt = (
        select(AuditSentence)
        .where(AuditSentence.audit_task_id == sentence.audit_task_id)
        .order_by(AuditSentence.sentence_index.asc())
    )
    rows = list((await db.execute(stmt)).scalars().all())
    scope = resolve_paraphrase_scope_sentences(rows, sentence, mode)
    starts = [int(s.start_char or 0) for s in scope]
    ends = [int(s.end_char or 0) for s in scope]
    start_char = min(starts) if starts else target_start
    end_char = max(ends) if ends else target_end
    positions = [target_start, start_char, max(start_char, end_char - 1), *starts]
    return start_char, end_char, positions


async def load_paraphrase_context(
    db: AsyncSession, sentence: AuditSentence, mode: str = "SENTENCE"
) -> tuple[ParaphraseContext | None, str | None]:
    """Muat konteks bagian untuk target parafrase dan kembalikan pesan penolakan bila dilarang."""
    try:
        task = (
            await db.execute(select(AuditTask).where(AuditTask.id == sentence.audit_task_id))
        ).scalar_one_or_none()
        if task is None:
            return None, None
        doc = (
            await db.execute(select(Document).where(Document.id == task.document_id))
        ).scalar_one_or_none()
        if doc is None or not doc.stored_filename:
            return None, None

        text = await asyncio.to_thread(
            get_or_extract_document_text, doc.id, doc.stored_filename, doc.mime_type
        )
        file_path = str(Path(settings.UPLOAD_DIR) / doc.stored_filename)
        smap = await asyncio.to_thread(
            get_or_build_section_map, doc.id, file_path, doc.mime_type
        )
        if not text or (not smap.sections and not smap.blocks):
            return None, None

        start_char, end_char, positions = await _resolve_scope_bounds(db, sentence, mode)
        ctx = build_context(smap, text, start_char, end_char)
        refuse_msg = _find_refusal(smap, positions)
        if refuse_msg:
            return ctx, refuse_msg
        return ctx, None
    except Exception:
        return None, None
