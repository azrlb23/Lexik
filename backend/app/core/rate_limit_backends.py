from __future__ import annotations

import logging
import threading
import time
from typing import Optional

import redis.asyncio as aioredis

from app.core.config import settings

logger = logging.getLogger(__name__)
_MEMORY_STORE_LIMIT = 10000


class RateLimiter:
    """Fixed-window async rate limiter backed by shared Redis pool with memory fallback."""

    def __init__(self, redis_url: Optional[str] = None) -> None:
        self._redis_url = redis_url if redis_url is not None else settings.REDIS_URL
        self._lock = threading.Lock()
        self._memory_store: dict[str, tuple[int, float]] = {}
        self._redis_client: Optional[aioredis.Redis] = None

    def _get_redis(self) -> aioredis.Redis:
        if self._redis_client is None:
            self._redis_client = aioredis.from_url(
                self._redis_url,
                socket_connect_timeout=0.5,
                socket_timeout=0.5,
                max_connections=32,
            )
        return self._redis_client

    def _check_memory(self, key: str, limit: int, window_s: int) -> tuple[bool, int]:
        now = time.monotonic()
        with self._lock:
            count, reset_at = self._memory_store.get(key, (0, 0.0))
            if now >= reset_at:
                count, reset_at = 0, now + window_s
            count += 1
            self._memory_store[key] = (count, reset_at)
            if len(self._memory_store) > _MEMORY_STORE_LIMIT:
                self._memory_store = {k: v for k, v in self._memory_store.items() if v[1] > now}
            if count > limit:
                return False, max(1, int(reset_at - now) + 1)
            return True, 0

    async def check(self, key: str, limit: int, window_s: int, fail_closed: bool = False) -> tuple[bool, int]:
        """Return (allowed, retry_after_s) using shared async Redis pool or memory fallback."""
        if not self._redis_url:
            return self._check_memory(key, limit, window_s)
        try:
            client = self._get_redis()
            redis_key = f"rl:{key}"
            count = int(await client.incr(redis_key))
            if count == 1:
                await client.expire(redis_key, window_s)
            if count > limit:
                ttl = int(await client.ttl(redis_key) or 0)
                if ttl <= 0:
                    await client.expire(redis_key, window_s)
                    ttl = window_s
                return False, max(1, ttl)
            return True, 0
        except Exception as err:  # noqa: BLE001
            logger.warning("Redis pembatas laju tidak tersedia, memakai memori proses (batas per proses): %s", err)
            if fail_closed and settings.ENVIRONMENT.lower() == "production":
                return False, 30
            return self._check_memory(key, limit, window_s)

    async def close(self) -> None:
        if self._redis_client is not None:
            await self._redis_client.aclose()
            self._redis_client = None
