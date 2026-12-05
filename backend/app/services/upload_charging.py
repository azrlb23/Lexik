from __future__ import annotations

import asyncio
import contextlib
import os

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.wallet import TokenTransaction, TokenWallet
from app.services.document_validator import write_upload_stream
from app.services.token_pricing import FREE_MAX_WORDS, compute_audit_cost, ensure_minimum_words, ensure_within_plan, exceeds_plan_limit
from app.services.upload_content import verify_content
from app.services.upload_filename import extension_of
from app.services.word_counter import count_strict_words_in_file

EMPTY_FILE_MESSAGE = "Berkas naskah kosong (0 bytes). Silakan unggah dokumen yang valid."


def remove_stored_file(stored_filename: str) -> None:
    path = os.path.join(settings.UPLOAD_DIR, stored_filename)
    if os.path.exists(path):
        with contextlib.suppress(OSError):
            os.remove(path)


async def stage_upload(file: UploadFile, user_role: str | None) -> tuple[str, int, str, int, int]:
    """Menulis berkas, menghitung kata, dan memvalidasi batas paket. Mengembalikan (nama, ukuran, sha256, kata, biaya)."""
    stored_fn, file_size, sha256 = await write_upload_stream(file, EMPTY_FILE_MESSAGE)
    try:
        path = os.path.join(settings.UPLOAD_DIR, stored_fn)
        ext = extension_of(file.filename)
        await asyncio.to_thread(
            verify_content,
            path, ext, file.content_type,
            settings.MAX_DOCX_UNCOMPRESSED_MB * 1024 * 1024, settings.MAX_DOCX_COMPRESSION_RATIO,
        )
        words = await asyncio.to_thread(count_strict_words_in_file, path, file.content_type)
        ensure_minimum_words(words, is_pdf=(ext == "pdf"))
        ensure_within_plan(user_role, words)
    except Exception:
        remove_stored_file(stored_fn)
        raise
    return stored_fn, file_size, sha256, words, compute_audit_cost(words)


async def debit_wallet(db: AsyncSession, user_id, cost: int) -> TokenWallet:
    """Mengunci dompet (SELECT ... FOR UPDATE), memeriksa saldo, lalu memotong token secara atomik."""
    wallet = (
        await db.execute(
            select(TokenWallet).where(TokenWallet.user_id == user_id).with_for_update().execution_options(populate_existing=True)
        )
    ).scalar_one_or_none()
    if not wallet:
        wallet = TokenWallet(user_id=user_id, balance=0)
        db.add(wallet)
        await db.flush()
    if wallet.balance < cost:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=f"Saldo token tidak mencukupi. Audit ini membutuhkan {cost} token. Saldo Anda: {wallet.balance}",
        )
    wallet.balance -= cost
    return wallet


async def refund_failed_dispatch(
    db: AsyncSession, task_id, user_id, token_cost: int, reason: str = "Antrean audit tidak tersedia"
) -> None:
    """Mengunci dompet dan mengembalikan token secara idempoten jika dispatch Celery gagal."""
    if token_cost <= 0:
        return
    wallet = (await db.execute(select(TokenWallet).where(TokenWallet.user_id == user_id).with_for_update().execution_options(populate_existing=True))).scalar_one_or_none()
    if not wallet:
        return
    already = (
        await db.execute(
            select(TokenTransaction).where(
                TokenTransaction.reference_id == task_id,
                TokenTransaction.transaction_type == "CREDIT_REFUND",
            )
        )
    ).scalar_one_or_none()
    if already:
        return
    wallet.balance += token_cost
    db.add(
        TokenTransaction(
            wallet_id=wallet.id,
            transaction_type="CREDIT_REFUND",
            amount=token_cost,
            balance_after=wallet.balance,
            reference_id=task_id,
            note=f"Pengembalian otomatis: {reason}",
        )
    )


async def refund_active_tasks_for_document(db: AsyncSession, doc_id, user_id) -> list[str]:
    """Kunci tugas aktif dokumen, batalkan + refund atomik, dan kembalikan daftar celery_task_id."""
    from datetime import datetime, timezone

    from app.models.audit import AuditTask

    tasks = (
        await db.execute(
            select(AuditTask)
            .where(AuditTask.document_id == doc_id, AuditTask.status.in_(["QUEUED", "PROCESSING"]))
            .with_for_update()
        )
    ).scalars().all()
    celery_ids: list[str] = []
    now = datetime.now(timezone.utc)
    for task in tasks:
        if not hasattr(task, "status") or not hasattr(task, "celery_task_id"):
            continue
        task.status = "CANCELLED"
        task.completed_at = now
        c_id = getattr(task, "celery_task_id", None)
        if isinstance(c_id, str) and c_id:
            celery_ids.append(c_id)
        debit = (
            await db.execute(
                select(TokenTransaction).where(
                    TokenTransaction.reference_id == task.id,
                    TokenTransaction.transaction_type == "DEBIT_AUDIT",
                )
            )
        ).scalar_one_or_none()
        if debit and abs(debit.amount) > 0:
            await refund_failed_dispatch(db, task.id, user_id, abs(debit.amount), reason="Dokumen dihapus saat audit aktif")
    return celery_ids


async def estimate_upload(file: UploadFile, user_role: str | None) -> dict:
    """Menghitung kata dan biaya tanpa menyimpan berkas dan tanpa memotong saldo."""
    stored_fn, _, _, words, cost = await stage_upload(file, None)
    remove_stored_file(stored_fn)
    return {
        "word_count": words,
        "token_cost": cost,
        "within_plan": not exceeds_plan_limit(user_role, words),
        "max_free_words": FREE_MAX_WORDS,
    }
