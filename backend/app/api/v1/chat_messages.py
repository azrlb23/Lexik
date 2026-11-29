from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_writer
from app.core.database import get_db
from app.models.chat import ChatMessage, ChatSession
from app.models.user import User
from app.schemas.chat import ChatHistoryItem
from app.schemas.common import APIResponse
from app.services.chat_references import remove_reference_line

router = APIRouter(prefix="/chat/messages", tags=["AI Assistant & Paraphrase"])


class RemoveReferenceRequest(BaseModel):
    line: str = Field(..., min_length=5, max_length=2000)


@router.post("/{message_id}/remove-reference", response_model=APIResponse[ChatHistoryItem])
async def remove_reference(
    message_id: uuid.UUID,
    payload: RemoveReferenceRequest,
    current_user: User = Depends(get_current_writer),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
):
    """Menghapus satu rujukan yang belum terverifikasi dari jawaban asisten milik pengguna."""
    stmt = select(ChatMessage).join(ChatSession, ChatMessage.session_id == ChatSession.id).where(
        ChatMessage.id == message_id, ChatSession.user_id == current_user.id, ChatMessage.role == "ASSISTANT"
    ).with_for_update(of=ChatMessage)
    msg = (await db.execute(stmt)).scalar_one_or_none()
    if not msg:
        raise HTTPException(status_code=404, detail="Pesan tidak ditemukan.")
    opts = dict(msg.suggested_options) if isinstance(msg.suggested_options, dict) else {}
    refs = [r for r in opts.get("references", []) if str(r.get("line", "")).strip() != payload.line.strip()]
    if len(refs) == len(opts.get("references", [])):
        raise HTTPException(status_code=404, detail="Rujukan tidak ditemukan pada pesan ini.")
    opts["references"] = refs
    msg.content = remove_reference_line(msg.content, payload.line)
    msg.suggested_options = opts
    await db.commit()
    item = ChatHistoryItem.model_validate(msg)
    item.citations, item.references = opts.get("citations", []), refs
    return APIResponse(message="Rujukan dihapus dari jawaban", data=item)
