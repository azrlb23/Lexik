from __future__ import annotations

import logging
import time

from fastapi import HTTPException, status

from app.core.config import settings

logger = logging.getLogger(__name__)

MAX_LOGIN_FAILURES = 5
LOCKOUT_WINDOW_S = 900
_LOCK_DETAIL = "Akun dikunci sementara selama 15 menit karena 5 kali percobaan masuk gagal. Silakan coba lagi nanti atau atur ulang kata sandi."
_LOCAL: dict[str, tuple[int, float]] = {}


def _key(email: str, ip_address: str | None = None) -> str:
    ip_part = f":{(ip_address or '').strip()}" if ip_address else ""
    return f"login_fail:{(email or '').lower().strip()}{ip_part}"


def _local_count(key: str) -> int:
    count, exp = _LOCAL.get(key, (0, 0.0))
    return count if exp > time.time() else 0


async def _redis_call(op: str, key: str) -> int | None:
    """Menjalankan operasi hitung di Redis; None bila Redis tidak tersedia."""
    try:
        import redis.asyncio as aioredis

        client = aioredis.from_url(settings.REDIS_URL, socket_connect_timeout=0.3, socket_timeout=0.3)
        try:
            if op == "get":
                return int(await client.get(key) or 0)
            if op == "incr":
                count = int(await client.incr(key))
                if count == 1:
                    await client.expire(key, LOCKOUT_WINDOW_S)
                return count
            await client.delete(key)
            return 0
        finally:
            await client.aclose()
    except Exception as err:  # noqa: BLE001
        logger.warning("Redis tidak tersedia untuk penguncian login, memakai memori proses: %s", err)
        return None


async def check_login_lock(email: str, ip_address: str | None = None) -> None:
    key = _key(email, ip_address)
    count = await _redis_call("get", key)
    if (_local_count(key) if count is None else count) >= MAX_LOGIN_FAILURES:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=_LOCK_DETAIL)


async def record_login_failure(email: str, ip_address: str | None = None) -> None:
    key = _key(email, ip_address)
    if await _redis_call("incr", key) is None:
        count, exp = _LOCAL.get(key, (0, 0.0))
        _LOCAL[key] = (count + 1, exp if exp > time.time() else time.time() + LOCKOUT_WINDOW_S)
        if len(_LOCAL) > 5000:
            _LOCAL.pop(next(iter(_LOCAL)))


async def clear_login_failures(email: str, ip_address: str | None = None) -> None:
    key = _key(email, ip_address)
    _LOCAL.pop(key, None)
    await _redis_call("del", key)
