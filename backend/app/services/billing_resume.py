from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.invoice import Invoice

logger = logging.getLogger(__name__)

_STATUS_LABEL = {
    "PAID": "sudah lunas",
    "EXPIRED": "sudah kedaluwarsa",
    "FAILED": "gagal",
    "CANCEL": "dibatalkan",
    "CHALLENGE": "sedang ditinjau",
}


def _is_expired(inv: Invoice) -> bool:
    expires = inv.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    return expires <= datetime.now(timezone.utc)


async def get_resumable_invoice(db: AsyncSession, user_id: uuid.UUID, order_id: str) -> Invoice:
    """Mengambil faktur PENDING milik pengguna yang masih bisa dibayar; menandai EXPIRED bila lewat batas."""
    stmt = select(Invoice).where(Invoice.order_id == order_id, Invoice.user_id == user_id).with_for_update()
    inv = (await db.execute(stmt)).scalar_one_or_none()
    if inv is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Pesanan tidak ditemukan.")
    if inv.status != "PENDING":
        label = _STATUS_LABEL.get(inv.status, inv.status.lower())
        raise HTTPException(status.HTTP_409_CONFLICT, f"Pesanan ini {label}.")
    if _is_expired(inv):
        inv.status = "EXPIRED"
        await db.commit()
        raise HTTPException(status.HTTP_409_CONFLICT, "Pesanan ini sudah kedaluwarsa. Buat pesanan baru.")
    if not inv.snap_token:
        raise HTTPException(status.HTTP_409_CONFLICT, "Pembayaran online untuk pesanan ini belum tersedia.")
    return inv


async def cancel_pending_invoice(
    db: AsyncSession,
    user_id: uuid.UUID,
    order_id: str,
    reason: str | None = None,
) -> Invoice:
    """Membatalkan faktur PENDING milik pengguna dengan penguncian baris atomik."""
    stmt = select(Invoice).where(Invoice.order_id == order_id, Invoice.user_id == user_id).with_for_update()
    inv = (await db.execute(stmt)).scalar_one_or_none()
    if inv is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Pesanan tidak ditemukan.")
    if inv.status != "PENDING":
        label = _STATUS_LABEL.get(inv.status, inv.status.lower())
        raise HTTPException(status.HTTP_409_CONFLICT, f"Pesanan ini {label}.")
    if _is_expired(inv):
        inv.status = "FAILED"
        await db.commit()
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Pesanan ini sudah melewati batas waktu dan ditandai gagal.",
        )
    inv.status = "CANCEL"
    await db.commit()
    logger.info("Invoice %s cancelled by user %s (reason=%s)", order_id, user_id, (reason or "-")[:200])
    return inv


async def expire_overdue_pending_invoices(
    db: AsyncSession,
    user_id: uuid.UUID | None = None,
) -> int:
    """Menandai faktur PENDING yang lewat batas waktu sebagai FAILED."""
    stmt = update(Invoice).where(
        Invoice.status == "PENDING",
        Invoice.expires_at <= datetime.now(timezone.utc),
    )
    if user_id is not None:
        stmt = stmt.where(Invoice.user_id == user_id)
    res = await db.execute(stmt.values(status="FAILED"))
    count = int(getattr(res, "rowcount", 0) or 0)
    if count > 0:
        await db.commit()
    return count
