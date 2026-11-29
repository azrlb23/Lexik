from __future__ import annotations

import time

_REFRESH_GRACE: dict[str, tuple[str, float]] = {}


def get_refresh_grace(token_hash: str) -> str | None:
    entry = _REFRESH_GRACE.get(token_hash)
    if entry and entry[1] > time.monotonic():
        return entry[0]
    _REFRESH_GRACE.pop(token_hash, None)
    return None


def set_refresh_grace(token_hash: str, access_token: str, ttl_s: float = 20.0) -> None:
    if len(_REFRESH_GRACE) > 2048:
        now = time.monotonic()
        for k in [k for k, (_, exp) in _REFRESH_GRACE.items() if exp <= now]:
            _REFRESH_GRACE.pop(k, None)
    _REFRESH_GRACE[token_hash] = (access_token, time.monotonic() + ttl_s)
