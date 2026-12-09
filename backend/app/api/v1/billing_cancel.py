from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_writer
from app.core.database import get_db
from app.models.user import User
from app.schemas.billing import InvoiceResponse
from app.schemas.common import APIResponse
from app.services.billing_resume import cancel_pending_invoice

router = APIRouter(prefix="/billing", tags=["Billing"])


class CancelInvoiceRequest(BaseModel):
    reason: str = Field(..., min_length=3, max_length=200)


@router.post("/invoices/{order_id}/cancel", response_model=APIResponse[InvoiceResponse])
async def cancel_invoice(
    order_id: str,
    payload: CancelInvoiceRequest,
    current_user: User = Depends(get_current_writer),
    db: AsyncSession = Depends(get_db),
):
    inv = await cancel_pending_invoice(db, current_user.id, order_id, payload.reason)
    return APIResponse(
        message="Pesanan berhasil dibatalkan.",
        data=InvoiceResponse.model_validate(inv),
    )
