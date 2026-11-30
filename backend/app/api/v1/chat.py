from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_writer
from app.api.v1.chat_common import charge_ai_usage, get_owned_sentence, read_wallet
from app.core.database import get_db
from app.llm.gateway import DualEngineLLMGateway
from app.models.chat import ChatMessage
from app.models.user import User
from app.schemas.chat import ChatMessageRequest, ChatMessageResponse
from app.schemas.common import APIResponse
from app.services.ai_concurrency import ai_user_slot
from app.services.assistant_service import AI_UNAVAILABLE, AssistantService
from app.services.chat_cited_context import used_citations
from app.services.chat_context import load_owned_documents
from app.services.chat_followup import followup_context, resolve_followup
from app.services.chat_highlights import is_highlight_request
from app.services.chat_postprocess import collapse_repetition
from app.services.chat_prompt import build_prompt, classify_task_and_engine
from app.services.chat_references import verify_references
from app.services.chat_sessions import (
    create_session, get_owned_session, last_assistant_citations, recent_history, session_document_ids,
)
from app.services.chat_turn import build_highlight_turn, build_turn_context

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


async def _save_turn(db: AsyncSession, session, payload: ChatMessageRequest, answer: str, options: dict) -> ChatMessage:
    now = datetime.now(timezone.utc)
    clean_answer = collapse_repetition(answer)
    db.add(ChatMessage(session_id=session.id, role="USER", content=payload.prompt, target_sentence_id=payload.sentence_id, seq=1, created_at=now))
    msg = ChatMessage(
        session_id=session.id, role="ASSISTANT", content=clean_answer, mode="CONSULTATION",
        target_sentence_id=payload.sentence_id, suggested_options=options, seq=2, created_at=now + timedelta(microseconds=1),
    )
    db.add(msg)
    session.updated_at = func.now()
    await db.commit()
    await db.refresh(msg)
    return msg


def _response(msg: ChatMessage, session, engine: str, quota: tuple, options: dict) -> APIResponse:
    trial, balance, allowance = quota
    return APIResponse(data=ChatMessageResponse(
        message_id=msg.id, session_id=session.id, role="ASSISTANT", content=msg.content, active_engine=engine,
        ai_trial_remaining=trial, balance=balance, ai_chat_allowance_remaining=allowance,
        citations=options.get("citations", []), references=options.get("references", []),
    ))


@router.post("/message", response_model=APIResponse[ChatMessageResponse])
async def send_chat_message(
    payload: ChatMessageRequest,
    current_user: User = Depends(get_current_writer),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
):
    AssistantService.check_academic_guardrail(payload.prompt)
    if payload.sentence_id is not None:
        await get_owned_sentence(db, payload.sentence_id, current_user.id)
    session, docs, history = await _resolve_session(db, current_user.id, payload)
    picked = resolve_followup(payload.prompt, await last_assistant_citations(db, session.id)) if payload.session_id else []
    wants_highlights = is_highlight_request(payload.prompt) and not picked
    if not wants_highlights:
        AssistantService.check_ai_quota_available(current_user, await read_wallet(db, current_user.id), mode="CHAT")

    if wants_highlights and docs:
        text, citations = await build_highlight_turn(db, current_user.id, docs)
        wallet = await read_wallet(db, current_user.id)
        quota = (wallet.ai_trial_remaining or 0, wallet.balance or 0, wallet.ai_chat_allowance_remaining or 0) if wallet else (0, 0, 0)
        options = {"citations": citations}
        return _response(await _save_turn(db, session, payload, text, options), session, "Data laporan (tanpa AI)", quota, options)
    if wants_highlights:
        AssistantService.check_ai_quota_available(current_user, await read_wallet(db, current_user.id), mode="CHAT")

    focus_id = payload.sentence_id or next((c["sentence_id"] for c in picked if c.get("sentence_id")), None)
    context, citations = await build_turn_context(db, current_user.id, docs, payload.prompt, focus_id, history, followup_context(picked))
    task_mode, engine_pref = payload.task_mode, payload.preferred_engine
    if engine_pref == "auto" and task_mode == "QA_DOCUMENT":
        task_mode, engine_pref = classify_task_and_engine(payload.prompt, bool(docs), doc_count=len(docs), history=history)
    prompt_text = build_prompt(payload.prompt, context, history, task_mode=task_mode)
    await db.commit()
    async with ai_user_slot(current_user.id, limit=1):
        ai_text, engine = await asyncio.to_thread(DualEngineLLMGateway().generate_text_with_failover, prompt_text, engine_pref)
    if not ai_text:
        await db.rollback()
        raise HTTPException(status_code=503, detail=AI_UNAVAILABLE)

    references = await asyncio.to_thread(verify_references, ai_text) if task_mode == "CITATION_ASSIST" or "10." in ai_text else []
    options = {"citations": used_citations(ai_text, citations), "references": references}
    quota = await charge_ai_usage(db, current_user, "CHAT", "CHAT_SESSION", session.id, "AI Chatbot token debit")
    return _response(await _save_turn(db, session, payload, ai_text, options), session, engine, quota, options)
