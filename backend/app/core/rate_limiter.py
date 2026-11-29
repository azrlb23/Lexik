from __future__ import annotations

import ipaddress
import os
from typing import Optional

from fastapi import Request
from fastapi.responses import JSONResponse

from app.core.rate_limit_backends import RateLimiter

RATE_RULES: tuple[tuple[str, int, int], ...] = (
    ("/api/v1/auth/login", 15, 60),
    ("/api/v1/auth/register", 15, 60),
    ("/api/v1/auth/forgot-password", 10, 60),
    ("/api/v1/auth/reset-password", 10, 60),
    ("/api/v1/auth/google/", 20, 60),
    ("/api/v1/auth/refresh", 30, 60),
    ("/api/v1/auth/verify-email", 10, 60),
    ("/api/v1/auth/resend-verification", 5, 60),
    ("/api/v1/documents/upload", 20, 60),
    ("/api/v1/documents/estimate", 30, 60),
    ("/api/v1/audits", 20, 60),
    ("/api/v1/billing/topup", 15, 60),
    ("/api/v1/chat/check-similarity", 30, 60),
    ("/api/v1/chat", 30, 60),
)
STRICT_PREFIXES: tuple[str, ...] = (
    "/api/v1/auth/register", "/api/v1/auth/forgot-password", "/api/v1/auth/reset-password",
    "/api/v1/auth/verify-email", "/api/v1/auth/resend-verification", "/api/v1/billing/topup",
)
_MUTATING_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})


def _is_trusted_proxy(peer: str) -> bool:
    try:
        addr = ipaddress.ip_address(peer)
    except ValueError:
        return False
    return addr.is_loopback or addr.is_private


def extract_client_ip(request: Request) -> str:
    peer = request.client.host if request.client and request.client.host else ""
    if peer and not _is_trusted_proxy(peer):
        return peer
    real_ip = request.headers.get("x-real-ip", "").strip()
    if real_ip:
        return real_ip
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        rightmost_hop = forwarded.split(",")[-1].strip()
        if rightmost_hop:
            return rightmost_hop
    return peer or "unknown"


def match_rate_rule(path: str, method: str) -> Optional[tuple[str, int, int]]:
    """Return (route_group_prefix, limit, window_s) for mutating requests matching RATE_RULES."""
    if method.upper() not in _MUTATING_METHODS:
        return None
    for prefix, limit, window_s in RATE_RULES:
        if path.startswith(prefix):
            return prefix, limit, window_s
    return None


rate_limiter = RateLimiter()


async def enforce_rate_limit(
    request: Request, limiter: Optional[RateLimiter] = None, force: bool = False
) -> Optional[JSONResponse]:
    """Check rate limit by route group; return HTTP 429 JSONResponse if exceeded."""
    if os.getenv("PYTEST_CURRENT_TEST") and not force:
        return None
    rule = match_rate_rule(request.url.path, request.method)
    if rule is None:
        return None
    route_group, limit, window_s = rule
    key = f"{request.method.upper()}:{route_group}:{extract_client_ip(request)}"
    strict = request.url.path.startswith(STRICT_PREFIXES)
    allowed, retry_after = await (limiter or rate_limiter).check(key, limit, window_s, fail_closed=strict)
    if not allowed:
        return JSONResponse(
            status_code=429,
            headers={"Retry-After": str(retry_after)},
            content={"detail": "Too many requests. Please try again later."},
        )
    return None
