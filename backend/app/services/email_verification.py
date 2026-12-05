from __future__ import annotations

import asyncio
import hashlib
import hmac
import time
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.verification_mail import send_verification_email
from app.models.user import User
from app.services.auth_security import check_otp_attempts, clear_otp_attempts, record_otp_failure

WINDOW_S = 600
_WRONG = "Kode verifikasi salah atau sudah kedaluwarsa."


def _code_for(user_id, window: int) -> str:
    digest = hmac.new(settings.SECRET_KEY.encode(), f"verify-email:{user_id}:{window}".encode(), hashlib.sha256).digest()
    return f"{int.from_bytes(digest[:4], 'big') % 1_000_000:06d}"


def current_code(user: User, now: float | None = None) -> str:
    """Kode 6 digit tanpa penyimpanan: HMAC dari id pengguna dan jendela waktu 10 menit."""
    return _code_for(user.id, int((now if now is not None else time.time()) // WINDOW_S))


def code_matches(user: User, submitted: str, now: float | None = None) -> bool:
    window = int((now if now is not None else time.time()) // WINDOW_S)
    return any(hmac.compare_digest(_code_for(user.id, w), (submitted or "").strip()) for w in (window, window - 1))


def schedule_verification_email(user: User) -> None:
    """Mengirim email di thread terpisah tanpa menunggu (gagal kirim tidak membatalkan pendaftaran)."""
    try:
        asyncio.get_running_loop().run_in_executor(None, send_verification_email, user.email, current_code(user), user.full_name)
    except RuntimeError:
        send_verification_email(user.email, current_code(user), user.full_name)


async def send_verification_email_now(user: User) -> bool:
    """Mengirim email verifikasi dan mengembalikan status keberhasilan pengiriman."""
    return await asyncio.to_thread(send_verification_email, user.email, current_code(user), user.full_name)


async def verify_user_email(db: AsyncSession, user: User, code: str) -> None:
    if user.email_verified_at is not None:
        return
    key = f"verify:{user.email}"
    await check_otp_attempts(key)
    if not code or not code.strip().isdigit() or len(code.strip()) != 6 or not code_matches(user, code):
        await record_otp_failure(key)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=_WRONG)
    user.email_verified_at = datetime.now(timezone.utc)
    await db.commit()
    await clear_otp_attempts(key)
