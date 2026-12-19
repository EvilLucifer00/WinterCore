"""Shared-storage-first rate limiting middleware (Redis with explicit in-memory dev fallback)."""

from __future__ import annotations

import logging
import time
from collections import defaultdict, deque
from threading import Lock
from typing import Optional

from starlette.concurrency import run_in_threadpool
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.core.config import get_settings

logger = logging.getLogger("seasonforge.ratelimit")

_REDIS_RETRY_DELAY_SECONDS = 30
_COMPUTE_PATH_FRAGMENTS = ("/simulations", "/optimize", "/recovery", "/replay")


def _extract_client_ip(request: Request, trusted_proxies: set[str]) -> str:
    """Resolve real client IP without trusting spoofable client-supplied headers."""
    peer_ip = request.client.host if request.client else "unknown"
    if trusted_proxies and peer_ip in trusted_proxies:
        real_ip = request.headers.get("X-Real-IP", "").strip()
        if real_ip:
            return real_ip
        forwarded = request.headers.get("X-Forwarded-For", "").strip()
        if forwarded:
            # Use rightmost hop appended by the trusted proxy, never the client-controlled first value
            hops = [h.strip() for h in forwarded.split(",") if h.strip()]
            if hops:
                return hops[-1]
    return peer_ip


class _RedisCounter:
    def __init__(self, redis_url: str) -> None:
        import redis
        from redis.backoff import NoBackoff
        from redis.retry import Retry

        self._client = redis.Redis.from_url(
            redis_url,
            decode_responses=True,
            socket_connect_timeout=1.0,
            socket_timeout=1.0,
            retry=Retry(NoBackoff(), 0),
        )

    def check_and_increment(self, key: str, limit: int, window_seconds: int = 60) -> tuple[bool, int]:
        bucket = int(time.time()) // window_seconds
        redis_key = f"sf:rl:{key}:{bucket}"
        count = self._client.incr(redis_key)
        if count == 1:
            self._client.expire(redis_key, window_seconds + 2)
        retry_after = max(1, window_seconds - (int(time.time()) % window_seconds))
        return count <= limit, retry_after


class _MemoryCounter:
    def __init__(self) -> None:
        self._lock = Lock()
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check_and_increment(self, key: str, limit: int, window_seconds: int = 60) -> tuple[bool, int]:
        now = time.time()
        cutoff = now - window_seconds
        with self._lock:
            dq = self._hits[key]
            while dq and dq[0] <= cutoff:
                dq.popleft()
            if len(dq) >= limit:
                retry_after = max(1, int(window_seconds - (now - dq[0])))
                return False, retry_after
            dq.append(now)
            return True, 0


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Per-IP rate limiter protecting compute-heavy simulation & write endpoints."""

    def __init__(self, app) -> None:
        super().__init__(app)
        settings = get_settings()
        self._redis: Optional[_RedisCounter] = None
        self._memory = _MemoryCounter()
        self._redis_retry_at = 0.0

        if settings.redis_url:
            try:
                self._redis = _RedisCounter(settings.redis_url)
                logger.info("Rate limiter using Redis backend.")
            except Exception as exc:
                logger.warning(
                    "Redis unavailable (%s); falling back to in-process rate limiter.", exc
                )

    async def _check(self, key: str, limit: int) -> tuple[bool, int]:
        if self._redis is not None and time.monotonic() >= self._redis_retry_at:
            try:
                return await run_in_threadpool(self._redis.check_and_increment, key, limit)
            except Exception as exc:
                if time.monotonic() >= self._redis_retry_at:
                    logger.warning("Redis rate-limit check failed (%s); using in-process fallback.", exc)
                self._redis_retry_at = time.monotonic() + _REDIS_RETRY_DELAY_SECONDS
        return self._memory.check_and_increment(key, limit)

    async def dispatch(self, request: Request, call_next) -> Response:
        settings = get_settings()
        if not settings.rate_limit_enabled or request.url.path in ("/", "/api/v1/health", "/api/v1/ready"):
            return await call_next(request)

        is_compute = request.method in ("POST", "PUT", "PATCH", "DELETE") and any(
            frag in request.url.path for frag in _COMPUTE_PATH_FRAGMENTS
        )
        limit = (
            settings.rate_limit_compute_per_minute
            if is_compute
            else settings.rate_limit_default_per_minute
        )
        client_ip = _extract_client_ip(request, settings.trusted_proxy_ip_list)
        bucket_name = "compute" if is_compute else "default"
        allowed, retry_after = await self._check(f"{bucket_name}:{client_ip}", limit)

        if not allowed:
            return JSONResponse(
                status_code=429,
                content={
                    "error": "RATE_LIMITED",
                    "message": "Too many requests. Please slow down and try again shortly.",
                    "detail": "Too many requests.",
                },
                headers={"Retry-After": str(retry_after)},
            )

        return await call_next(request)
