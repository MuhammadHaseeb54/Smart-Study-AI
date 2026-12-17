from __future__ import annotations

from collections import defaultdict, deque
from collections.abc import Callable
import threading
import time
import uuid

from fastapi import Depends, HTTPException, Request, status
from redis.exceptions import RedisError

from app.core.config import get_settings
from app.core.dependencies import get_current_user
from app.core.redis import get_redis_client
from app.models.user import User

_lock = threading.Lock()
_buckets: dict[str, deque[float]] = defaultdict(deque)
_redis_retry_after: float = 0.0


def clear_rate_limit_buckets() -> None:
    with _lock:
        _buckets.clear()


def _extract_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        first_hop = forwarded.split(",")[0].strip()
        if first_hop:
            return first_hop[:64]
    if request.client and request.client.host:
        return request.client.host[:64]
    return "unknown"


def _consume_token(key: str, *, max_requests: int, window_seconds: int) -> bool:
    """Use Redis sliding window when connected (production multi-worker), else in-memory fallback."""
    global _redis_retry_after
    settings = get_settings()
    now_mono = time.monotonic()

    # Skip Redis attempts during unit tests or temporary Redis backoff so latency stays <1ms
    if settings.APP_ENV.lower() != "test" and now_mono >= _redis_retry_after:
        client = None
        try:
            client = get_redis_client()
            now_epoch = time.time()
            redis_key = f"smartstudy:rl:{key}"
            member = f"{now_epoch}:{uuid.uuid4().hex[:8]}"
            pipe = client.pipeline()
            pipe.zremrangebyscore(redis_key, 0, now_epoch - window_seconds)
            pipe.zcard(redis_key)
            _, current_count = pipe.execute()
            if int(current_count) >= max_requests:
                return False
            pipe = client.pipeline()
            pipe.zadd(redis_key, {member: now_epoch})
            pipe.expire(redis_key, window_seconds + 5)
            pipe.execute()
            return True
        except RedisError:
            # Back off Redis checks for 60s when running locally without Redis
            _redis_retry_after = now_mono + 60.0
        finally:
            if client is not None:
                try:
                    client.close()
                except Exception:
                    pass

    cutoff = now_mono - window_seconds
    with _lock:
        entries = _buckets[key]
        while entries and entries[0] <= cutoff:
            entries.popleft()
        if len(entries) >= max_requests:
            return False
        entries.append(now_mono)
        return True


def rate_limit(scope: str, *, max_requests: int, window_seconds: int) -> Callable[..., None]:
    """Per-user sliding-window rate limiter for authenticated API endpoints."""

    def _check_limit(
        request: Request,
        current_user: User = Depends(get_current_user),
    ) -> None:
        key = f"{scope}:{current_user.id}"
        if not _consume_token(key, max_requests=max_requests, window_seconds=window_seconds):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please wait a moment before trying again.",
            )

    return _check_limit


def ip_rate_limit(scope: str, *, max_requests: int, window_seconds: int) -> Callable[..., None]:
    """Per-IP sliding-window rate limiter for public authentication endpoints."""

    def _check_limit(request: Request) -> None:
        client_ip = _extract_client_ip(request)
        key = f"ip:{scope}:{client_ip}"
        if not _consume_token(key, max_requests=max_requests, window_seconds=window_seconds):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many authentication attempts. Please wait a moment and try again.",
            )

    return _check_limit
