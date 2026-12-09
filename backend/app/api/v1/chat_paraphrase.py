from __future__ import annotations

import asyncio
import html

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_writer
from app.api.v1.chat_common import charge_ai_usage, get_owned_sentence, read_wallet
from app.core.database import get_db
from app.core.rate_limiter import rate_limiter
from app.models.audit import AuditReport, AuditSentence, AuditTask
from app.models.user import User
from app.schemas.chat import ApplyParaphraseRequest, ApplyParaphraseResponse, ParaphraseRequest, ParaphraseResponse, ParaphraseVariation
from app.schemas.common import APIResponse
from app.services.ai_concurrency import ai_user_slot
from app.services.assistant_service import AssistantService
from app.services.html_document_service import load_revised_html, plain_text_to_html, sanitize_editor_html, save_revised_html
from app.services.ooxml_block_locator import apply_rich_inline_to_matching_paragraph
from app.services.ooxml_run_stitcher import patch_sentence_in_docx
from app.services.paraphrase_recheck import recheck_replacement
from app.services.paraphrase_scope import _active_sentence_text, resolve_paraphrase_scope_sentences, resolve_paraphrase_scope_text
from app.services.paraphrase_section_loader import load_paraphrase_context
from app.services.paraphrase_sources import load_scope_sources
from app.services.paraphrase_validation import check_standalone_shape
from app.services.working_docx_store import ensure_working_docx

router = APIRouter(prefix="/chat", tags=["AI Assistant & Paraphrase"])


def _sync_sidecar_html(report: AuditReport, old_snippet: str, selected_text: str, selected_html: str) -> None:
    clean_html = sanitize_editor_html(selected_html)
    if not clean_html.strip():
        return
    base_html = load_revised_html(report.id) or plain_text_to_html(report.document_text or "")
    raw = [c for c in (old_snippet, html.escape(old_snippet, quote=False), selected_text.strip()) if c]
    targets = ([f"<p>{c}</p>" for c in raw] if clean_html.lstrip().startswith("<p") else []) + raw
    updated = next((base_html.replace(t, clean_html, 1) for t in targets if t in base_html), "")
    if not updated:
        updated = f"{base_html}{clean_html}" if clean_html.lstrip().startswith("<") else f"{base_html}<p>{clean_html}</p>"
    save_revised_html(report.id, updated)


def _sync_working_docx(report: AuditReport, old_scope_text: str, selected_text: str, selected_html: str | None) -> None:
    working_path = ensure_working_docx(report)
    if working_path is None or not old_scope_text:
        return
    if selected_html and apply_rich_inline_to_matching_paragraph(working_path, old_scope_text, selected_html):
        return
    patch_sentence_in_docx(working_path, old_scope_text, selected_text)


@router.post("/paraphrase", response_model=APIResponse[ParaphraseResponse])
async def paraphrase_sentence(
    payload: ParaphraseRequest,
    current_user: User = Depends(get_current_writer),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
):
    sentence = await get_owned_sentence(db, payload.sentence_id, current_user.id)
    ctx, refuse_msg = await load_paraphrase_context(db, sentence, payload.mode)
    if refuse_msg:
        raise HTTPException(status_code=422, detail=refuse_msg)
    AssistantService.check_ai_quota_available(current_user, await read_wallet(db, current_user.id), mode=payload.mode)
    scope_text = await resolve_paraphrase_scope_text(db, sentence, payload.mode)
    sources = await load_scope_sources(db, sentence, payload.mode)
    await db.commit()
    async with ai_user_slot(current_user.id, limit=1):
        variations, active_engine = await asyncio.to_thread(
            AssistantService.generate_paraphrase_variations,
            scope_text, mode=payload.mode, preferred_engine=payload.preferred_engine,
            source_texts=sources, context=ctx,
        )
    await charge_ai_usage(db, current_user, payload.mode, "AUDIT_SENTENCE", sentence.id, f"Paraphrase {payload.mode} token debit")
    await db.commit()
    return APIResponse(data=ParaphraseResponse(sentence_id=payload.sentence_id, mode=payload.mode, variations=[ParaphraseVariation(**v) for v in variations], active_engine=active_engine))


@router.post("/apply-paraphrase", response_model=APIResponse[ApplyParaphraseResponse])
async def apply_paraphrase(
    payload: ApplyParaphraseRequest,
    current_user: User = Depends(get_current_writer),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
):
    await get_owned_sentence(db, payload.sentence_id, current_user.id)
    check_standalone_shape(payload.selected_text)
    if len(payload.selected_text) > 3000:
        raise HTTPException(status_code=400, detail="Teks pengganti maksimal 3.000 karakter.")
    allowed, _ = await rate_limiter.check(f"recheck_daily:{current_user.id}", limit=60, window_s=86400)
    if not allowed:
        raise HTTPException(status_code=429, detail="Batas harian pemeriksaan ulang parafrase tercapai.")
    async with ai_user_slot(current_user.id, limit=1):
        verdict = await asyncio.to_thread(recheck_replacement, payload.selected_text)
    if not verdict.passed:
        raise HTTPException(status_code=400, detail=f"PARAPHRASE_TOO_SIMILAR: {verdict.reason}")
    sentence = await get_owned_sentence(db, payload.sentence_id, current_user.id, lock=True)
    report = (await db.execute(
        select(AuditReport)
        .options(selectinload(AuditReport.audit_task).selectinload(AuditTask.document))
        .where(AuditReport.audit_task_id == sentence.audit_task_id)
        .with_for_update()
    )).scalar_one_or_none()
    all_list = list((await db.execute(select(AuditSentence).where(AuditSentence.audit_task_id == sentence.audit_task_id))).scalars().all())
    ordered = sorted(all_list, key=lambda s: int(getattr(s, "sentence_index", 0) or 0))
    scope_sents = resolve_paraphrase_scope_sentences(ordered, sentence, payload.mode)
    old_snippet = _active_sentence_text(sentence)
    old_scope_text = " ".join(t for s in scope_sents if (t := _active_sentence_text(s))).strip() or old_snippet
    result = AssistantService.apply_paraphrase_in_place(sentence, payload.selected_text, all_list, report, mode=payload.mode, recheck_level=verdict.level)
    if report is not None:
        if payload.selected_html:
            _sync_sidecar_html(report, old_snippet, payload.selected_text, payload.selected_html)
        _sync_working_docx(report, old_scope_text, payload.selected_text, payload.selected_html)
    await db.commit()
    return APIResponse(data=ApplyParaphraseResponse(**result))
