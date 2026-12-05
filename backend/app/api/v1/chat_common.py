from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import AuditSentence, AuditTask
from app.models.user import User
from app.models.wallet import TokenTransaction, TokenWallet
from app.services.assistant_service import AssistantService
from app.services.audit_log_helper import record_token_debit


async def read_wallet(db: AsyncSession, user_id) -> TokenWallet | None:
    return (await db.execute(select(TokenWallet).where(TokenWallet.user_id == user_id))).scalar_one_or_none()


async def lock_wallet(db: AsyncSession, user_id) -> TokenWallet:
    res = await db.execute(
        select(TokenWallet).where(TokenWallet.user_id == user_id).with_for_update().execution_options(populate_existing=True)
    )
    wallet = res.scalar_one_or_none()
    if not wallet:
        wallet = TokenWallet(user_id=user_id, balance=0, ai_trial_remaining=0)
        db.add(wallet)
        await db.flush()
    return wallet


async def charge_ai_usage(db: AsyncSession, user: User, mode: str, ref_type: str, ref_id, note: str):
    wallet = await lock_wallet(db, user.id)
    trial_rem, bal, allow_rem, token_ded = AssistantService.consume_ai_quota(user, wallet, mode=mode)
    if token_ded:
        db.add(TokenTransaction(
            wallet_id=wallet.id, transaction_type="DEBIT_CHAT_PARAPHRASE", amount=-1,
            balance_after=wallet.balance, reference_id=ref_id, note=note,
        ))
        record_token_debit(db, user.id, ref_type, ref_id, 1, note)
    return trial_rem, bal, allow_rem


async def get_owned_sentence(db: AsyncSession, sentence_id, user_id, lock: bool = False) -> AuditSentence:
    stmt = select(AuditSentence).join(AuditTask, AuditSentence.audit_task_id == AuditTask.id).where(
        AuditSentence.id == sentence_id, AuditTask.user_id == user_id
    )
    if lock:
        stmt = stmt.with_for_update(of=AuditSentence)
    sentence = (await db.execute(stmt)).scalar_one_or_none()
    if not sentence:
        raise HTTPException(status_code=404, detail="Sentence not found")
    return sentence
