from redis import Redis

from app.core.config import settings

redis_client = Redis.from_url(
    settings.redis_url,
    decode_responses=True,
    socket_connect_timeout=1,
    socket_timeout=1,
    health_check_interval=30,
)


def get_redis() -> Redis:
    return redis_client


def url_cache_key(code: str) -> str:
    return f"short-url:{code}"
