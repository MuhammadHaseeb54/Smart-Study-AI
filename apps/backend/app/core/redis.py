from typing import Any

from redis import Redis
from redis.exceptions import RedisError

from app.core.config import get_settings


def get_redis_client() -> Redis:
    settings = get_settings()
    return Redis.from_url(
        settings.REDIS_URL,
        decode_responses=True,
        socket_connect_timeout=1.0,
        socket_timeout=1.0,
    )


def check_redis_health() -> dict[str, Any]:
    """Check Redis connectivity without exposing credentials, URLs, or internal details."""
    client = get_redis_client()
    try:
        client.ping()
        return {"status": "connected", "configured": True}
    except RedisError:
        return {"status": "unavailable", "configured": True}
    finally:
        try:
            client.close()
        except Exception:
            pass
