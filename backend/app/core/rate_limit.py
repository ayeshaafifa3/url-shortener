import logging

from fastapi import Depends, HTTPException, Request, status
from redis import Redis
from redis.exceptions import RedisError

from app.cache import get_redis
from app.core.config import settings

logger = logging.getLogger(__name__)

_INCREMENT_WITH_EXPIRY = """
local count = redis.call('INCR', KEYS[1])
if count == 1 then
    redis.call('EXPIRE', KEYS[1], ARGV[1])
end
return count
"""


def enforce_url_creation_rate_limit(
    request: Request,
    cache: Redis = Depends(get_redis),
) -> None:
    client_ip = request.client.host if request.client else "unknown"
    key = f"rate-limit:create-url:{client_ip}"
    try:
        request_count = int(
            cache.eval(
                _INCREMENT_WITH_EXPIRY,
                1,
                key,
                settings.rate_limit_window_seconds,
            )
        )
        if request_count > settings.url_create_rate_limit_per_minute:
            ttl = cache.ttl(key)
            retry_after = ttl if ttl > 0 else settings.rate_limit_window_seconds
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many URL creation requests. Please try again later.",
                headers={"Retry-After": str(retry_after)},
            )
    except RedisError as error:
        logger.exception("Redis rate limiter is unavailable.")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="URL creation is temporarily unavailable.",
        ) from error
