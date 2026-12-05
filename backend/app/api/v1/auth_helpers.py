import re
from datetime import datetime, timezone

from fastapi import APIRouter, Body, Depends, HTTPException, Response, status
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.session_revocation import end_all_sessions
from app.api.deps import get_current_writer
from app.core.config import settings
from app.core.database import get_db
from app.core.security import get_password_hash, verify_password
from app.models.session import Session
from app.models.user import User
from app.models.wallet import TokenWallet
from app.schemas.auth import ChangePasswordRequest, DeleteAccountRequest, UserProfileResponse, UserProfileUpdate
from app.schemas.common import APIResponse
from app.services.auth_service import AuthService

helpers_router = APIRouter()


def validate_strong_password(password: str) -> None:
    if len(password) < 8:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Kata sandi minimal harus 8 karakter.")
    if not re.search(r"[A-Z]", password):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Kata sandi harus mengandung minimal 1 huruf kapital (A-Z).")
    if not re.search(r"[a-z]", password):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Kata sandi harus mengandung minimal 1 huruf kecil (a-z).")
    if not re.search(r"\d", password):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Kata sandi harus mengandung minimal 1 angka (0-9).")
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>\-_+=\[\]\\/`~]", password):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Kata sandi harus mengandung minimal 1 karakter khusus / simbol.")


def format_user_profile(
    user: User,
    balance: int = 0,
    ai_trial: int = 0,
    ai_chat: int = 0,
) -> UserProfileResponse:
    return UserProfileResponse(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        role=user.role,
        is_active=user.is_active,
        created_at=user.created_at or datetime.now(timezone.utc),  # noqa: UP017
        token_balance=balance,
        ai_trial_remaining=ai_trial,
        ai_chat_allowance_remaining=ai_chat,
        email_verified=user.email_verified_at is not None,
    )


def set_refresh_cookie(response: Response, refresh_token: str, days: int | None = 7) -> None:
    is_prod = getattr(settings, "ENVIRONMENT", "").lower() == "production"
    cookie_kwargs: dict = {
        "key": "refresh_token",
        "value": refresh_token,
        "httponly": True,
        "samesite": "lax",
        "secure": is_prod,
    }
    if days is not None:
        cookie_kwargs["max_age"] = days * 24 * 3600
    response.set_cookie(**cookie_kwargs)


def clear_refresh_cookie(response: Response) -> None:
    is_prod = getattr(settings, "ENVIRONMENT", "").lower() == "production"
    response.delete_cookie(
        key="refresh_token",
        httponly=True,
        samesite="lax",
        secure=is_prod,
        path="/",
    )


async def get_user_wallet_balance(db: AsyncSession, user_id) -> int:
    stmt = select(TokenWallet).where(TokenWallet.user_id == user_id)
    res = await db.execute(stmt)
    wallet = res.scalar_one_or_none()
    return wallet.balance if wallet else 0


async def get_user_wallet_info(db: AsyncSession, user_id) -> tuple[int, int, int]:
    stmt = select(TokenWallet).where(TokenWallet.user_id == user_id)
    res = await db.execute(stmt)
    wallet = res.scalar_one_or_none()
    if not wallet:
        return 0, 0, 0
    return wallet.balance, wallet.ai_trial_remaining, wallet.ai_chat_allowance_remaining


@helpers_router.patch("/profile", response_model=APIResponse[UserProfileResponse])
async def update_profile(
    req: UserProfileUpdate,
    current_user: User = Depends(get_current_writer),
    db: AsyncSession = Depends(get_db),
):
    if req.full_name is not None:
        current_user.full_name = req.full_name
    await db.commit()
    await db.refresh(current_user)
    bal, trial, chat = await get_user_wallet_info(db, current_user.id)
    return APIResponse(message="Profile updated", data=format_user_profile(current_user, bal, trial, chat))


@helpers_router.patch("/change-password", response_model=APIResponse[dict])
@helpers_router.post("/change-password", response_model=APIResponse[dict])
async def change_password(
    req: ChangePasswordRequest,
    current_user: User = Depends(get_current_writer),
    db: AsyncSession = Depends(get_db),
):
    if not verify_password(req.old_password, current_user.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect")
    validate_strong_password(req.new_password)
    if verify_password(req.new_password, current_user.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Kata sandi baru tidak boleh sama dengan kata sandi lama.")
    current_user.password_hash = get_password_hash(req.new_password)
    await end_all_sessions(db, current_user.id)
    await db.commit()
    return APIResponse(message="Password changed successfully", data={})


@helpers_router.delete("/me", response_model=APIResponse[dict])
async def delete_own_account(
    response: Response,
    req: DeleteAccountRequest | None = Body(default=None),
    current_user: User = Depends(get_current_writer),
    db: AsyncSession = Depends(get_db),
):
    if getattr(current_user, "password_hash", None):
        if not req or not req.password or not verify_password(req.password, current_user.password_hash):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Kata sandi konfirmasi salah atau wajib diisi.")
    elif not req or not req.confirm:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Konfirmasi penghapusan akun wajib diisi.")
    await AuthService.delete_user_account(db, current_user)
    clear_refresh_cookie(response)
    return APIResponse(message="Akun dan seluruh data pribadi naskah Anda telah dihapus secara permanen", data={})


delete_my_account = delete_own_account


