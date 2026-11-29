from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.api.v1.auth_helpers import format_user_profile, get_user_wallet_info
from app.core.database import get_db
from app.models.user import User
from app.schemas.auth import UserProfileResponse, VerifyEmailRequest
from app.schemas.common import APIResponse
from app.services.auth_security import clear_otp_attempts
from app.services.email_verification import send_verification_email_now, verify_user_email
from app.services.upload_limits import enforce_rate_limit

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/verify-email", response_model=APIResponse[UserProfileResponse])
async def verify_email(
    req: VerifyEmailRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
):
    await verify_user_email(db, current_user, req.code)
    balance, trial, chat = await get_user_wallet_info(db, current_user.id)
    return APIResponse(message="Email berhasil diverifikasi", data=format_user_profile(current_user, balance, trial, chat))


@router.post("/resend-verification", response_model=APIResponse[dict])
async def resend_verification(current_user: User = Depends(get_current_user)):  # noqa: B008
    if current_user.email_verified:
        return APIResponse(message="Email sudah terverifikasi", data={"sent": False})
    await enforce_rate_limit(str(current_user.id), "email_verify_resend", limit=3, detail="Terlalu sering meminta kode. Tunggu sebentar.")
    await clear_otp_attempts(f"verify:{current_user.email}")
    sent = await send_verification_email_now(current_user)
    if not sent:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "EMAIL_001", "message": "Layanan pengiriman email sedang tidak tersedia. Coba lagi nanti."},
        )
    return APIResponse(message="Kode verifikasi dikirim ke email Anda", data={"sent": True})
