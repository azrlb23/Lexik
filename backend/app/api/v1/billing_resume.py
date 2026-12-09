from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_writer
from app.core.config import settings
from app.core.database import get_db
from app.models.user import User
from app.schemas.billing import TopupResponse
from app.schemas.common import APIResponse
from app.services.billing_resume import get_resumable_invoice
from app.services.midtrans_snap import client_key, snap_enabled

router = APIRouter(prefix="/billing", tags=["Billing"])


@router.post("/invoices/{order_id}/resume", response_model=APIResponse[TopupResponse])
async def resume_payment(
    order_id: str,
    current_user: User = Depends(get_current_writer),
    db: AsyncSession = Depends(get_db),
):
    inv = await get_resumable_invoice(db, current_user.id, order_id)
    return APIResponse(
        message="Pesanan menunggu pembayaran dapat dilanjutkan.",
        data=TopupResponse(
            order_id=inv.order_id,
            snap_token=inv.snap_token,
            gross_amount=inv.gross_amount,
            package_name=inv.package_name,
            token_amount=inv.token_amount,
            payment_ready=snap_enabled() and not inv.snap_token.startswith("SNAP-"),
            client_key=client_key(),
            is_production=settings.MIDTRANS_IS_PRODUCTION,
        ),
    )
