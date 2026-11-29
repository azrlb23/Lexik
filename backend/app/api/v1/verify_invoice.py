from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.invoice import Invoice
from app.models.user import User
from app.schemas.common import APIResponse

router = APIRouter(tags=["Public Verification"])


def mask_email(email: str | None) -> str:
    raw = (email or "").strip()
    if "@" not in raw:
        return "***"
    local, domain = raw.split("@", 1)
    prefix = local[:2] if len(local) > 2 else local[:1]
    return f"{prefix}***@{domain}"


@router.get("/verify/invoice/{order_id}", response_model=APIResponse[dict])
async def verify_invoice_public(order_id: str, db: AsyncSession = Depends(get_db)):  # noqa: B008
    clean_id = (order_id or "").strip()
    if not clean_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice tidak ditemukan.")
    row = (
        await db.execute(select(Invoice, User.email).join(User, User.id == Invoice.user_id).where(Invoice.order_id == clean_id))
    ).first()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice tidak ditemukan.")
    inv, email = row
    return APIResponse(
        message="Invoice terverifikasi",
        data={
            "valid": True,
            "order_id": inv.order_id,
            "status": inv.status,
            "package_name": inv.package_name,
            "token_amount": inv.token_amount,
            "gross_amount": float(inv.gross_amount or 0),
            "created_at": inv.created_at,
            "paid_at": inv.paid_at,
            "customer_email": mask_email(email),
        },
    )
