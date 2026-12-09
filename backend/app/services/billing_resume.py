from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.invoice import Invoice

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
