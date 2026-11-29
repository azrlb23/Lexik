from __future__ import annotations

import asyncio

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_writer
from app.api.v1.chat_common import charge_ai_usage, get_owned_sentence, read_wallet
from app.core.database import get_db
from app.core.rate_limiter import rate_limiter
from app.models.audit import AuditReport, AuditSentence
from app.models.user import User
from app.schemas.chat import (
    ApplyParaphraseRequest, ApplyParaphraseResponse, ParaphraseRequest, ParaphraseResponse, ParaphraseVariation,
)
from app.schemas.common import APIResponse
from app.services.ai_concurrency import ai_user_slot
from app.services.assistant_service import AssistantService
from app.services.paraphrase_sources import load_scope_sources
from app.services.paraphrase_recheck import recheck_replacement
from app.services.paraphrase_scope import resolve_paraphrase_scope_text
from app.services.paraphrase_validation import check_standalone_shape

router = APIRouter(prefix="/chat", tags=["AI Assistant & Paraphrase"])


@router.post("/paraphrase", response_model=APIResponse[ParaphraseResponse])
async def paraphrase_sentence(
    payload: ParaphraseRequest,
    current_user: User = Depends(get_current_writer),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
):
    sentence = await get_owned_sentence(db, payload.sentence_id, current_user.id)
    AssistantService.check_ai_quota_available(current_user, await read_wallet(db, current_user.id), mode=payload.mode)
    scope_text = await resolve_paraphrase_scope_text(db, sentence, payload.mode)
    sources = await load_scope_sources(db, sentence, payload.mode)
    await db.commit()
    async with ai_user_slot(current_user.id, limit=1):
        variations, active_engine = await asyncio.to_thread(
            AssistantService.generate_paraphrase_variations, scope_text, mode=payload.mode, preferred_engine=payload.preferred_engine, source_texts=sources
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
    if str(getattr(current_user, "role", "FREE") or "FREE").upper() == "FREE":
        raise HTTPException(status_code=403, detail="PREMIUM_REQUIRED: Fitur parafrase hanya tersedia untuk akun Premium.")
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
        select(AuditReport).where(AuditReport.audit_task_id == sentence.audit_task_id).with_for_update()
    )).scalar_one_or_none()
    all_s = (await db.execute(select(AuditSentence).where(AuditSentence.audit_task_id == sentence.audit_task_id))).scalars().all()
    result = AssistantService.apply_paraphrase_in_place(sentence, payload.selected_text, list(all_s), report, mode=payload.mode, recheck_level=verdict.level)
    await db.commit()
    return APIResponse(data=ApplyParaphraseResponse(**result))
