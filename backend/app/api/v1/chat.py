from __future__ import annotations

import asyncio

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_writer
from app.api.v1.chat_common import charge_ai_usage, get_owned_sentence, read_wallet
from app.core.database import get_db
from app.llm.gateway import DualEngineLLMGateway
from app.models.audit import AuditReport, AuditSentence, AuditTask
from app.models.chat import ChatMessage
from app.models.user import User
from app.models.wallet import TokenTransaction, TokenWallet
from app.schemas.chat import (
    ApplyParaphraseRequest, ApplyParaphraseResponse, ChatMessageRequest,
    ChatMessageResponse, ParaphraseRequest, ParaphraseResponse, ParaphraseVariation,
)
from app.schemas.common import APIResponse
from app.services.ai_concurrency import ai_user_slot
from app.services.assistant_service import AI_UNAVAILABLE, AssistantService
from app.services.audit_log_helper import record_token_debit
from app.services.chat_audit_context import load_chat_audit_bundle
from app.services.chat_context import build_document_context_async, load_owned_documents
from app.services.chat_prompt import build_prompt, classify_task_and_engine
from app.services.chat_sessions import create_session, get_owned_session, recent_history, session_document_ids
from app.services.paraphrase_scope import resolve_paraphrase_scope_text

router = APIRouter(prefix="/chat", tags=["AI Assistant & Paraphrase"])


async def _resolve_session(db: AsyncSession, user_id, payload: ChatMessageRequest):
    """Menentukan sesi (lama atau baru), naskah konteksnya, dan riwayat singkat."""
    if payload.session_id:
        session = await get_owned_session(db, user_id, payload.session_id)
        doc_ids = await session_document_ids(db, session.id)
        return session, await load_owned_documents(db, user_id, doc_ids), await recent_history(db, session.id)
    doc_ids = payload.all_document_ids()
    docs = await load_owned_documents(db, user_id, doc_ids)
    session = await create_session(db, user_id, doc_ids, payload.prompt)
    return session, docs, []


@router.post("/message", response_model=APIResponse[ChatMessageResponse])
async def send_chat_message(
    payload: ChatMessageRequest,
    current_user: User = Depends(get_current_writer),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
):
    AssistantService.check_academic_guardrail(payload.prompt)
    AssistantService.check_ai_quota_available(current_user, await read_wallet(db, current_user.id), mode="CHAT")
    if payload.sentence_id is not None:
        await get_owned_sentence(db, payload.sentence_id, current_user.id)
    session, docs, history = await _resolve_session(db, current_user.id, payload)
    focus_and_audit_ctx, audited_map = await load_chat_audit_bundle(db, current_user.id, docs, payload.sentence_id)
    context = await build_document_context_async(docs, payload.prompt, focus_context=focus_and_audit_ctx, audited_map=audited_map)
    task_mode, engine_pref = payload.task_mode, payload.preferred_engine
    if engine_pref == "auto" and task_mode == "QA_DOCUMENT":
        task_mode, engine_pref = classify_task_and_engine(payload.prompt, bool(docs), doc_count=len(docs), history=history)
    prompt_text = build_prompt(payload.prompt, context, history, task_mode=task_mode)
    async with ai_user_slot(current_user.id, limit=1):
        ai_text, engine = await asyncio.to_thread(DualEngineLLMGateway().generate_text_with_failover, prompt_text, engine_pref)
    if not ai_text:
        await db.rollback()
        raise HTTPException(status_code=503, detail=AI_UNAVAILABLE)

    trial_rem, bal, allow_rem = await charge_ai_usage(db, current_user, "CHAT", "CHAT_SESSION", session.id, "AI Chatbot token debit")
    db.add(ChatMessage(session_id=session.id, role="USER", content=payload.prompt, target_sentence_id=payload.sentence_id))
    assistant_msg = ChatMessage(session_id=session.id, role="ASSISTANT", content=ai_text, mode="CONSULTATION", target_sentence_id=payload.sentence_id)
    db.add(assistant_msg)
    session.updated_at = func.now()
    await db.commit()
    await db.refresh(assistant_msg)
    return APIResponse(data=ChatMessageResponse(
        message_id=assistant_msg.id, session_id=session.id, role="ASSISTANT",
        content=assistant_msg.content, active_engine=engine,
        ai_trial_remaining=trial_rem, balance=bal, ai_chat_allowance_remaining=allow_rem,
    ))
