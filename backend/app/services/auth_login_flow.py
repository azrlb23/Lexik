from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.auth import UserLoginRequest
from app.services.auth_service import AuthService
from app.services.login_lockout import check_login_lock, clear_login_failures, record_login_failure


async def guarded_authenticate(db: AsyncSession, req: UserLoginRequest, user_agent: str | None, ip_addr: str | None):
    """Login dengan penguncian per akun: kegagalan dari banyak IP tetap dihitung untuk email yang sama."""
    await check_login_lock(req.email)
    try:
        result = await AuthService.authenticate_user(db, req, user_agent=user_agent, ip_address=ip_addr)
    except HTTPException as exc:
        if exc.status_code == status.HTTP_401_UNAUTHORIZED:
            await record_login_failure(req.email)
        raise
    await clear_login_failures(req.email)
    return result
