import logging
import math
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import RedirectResponse
from redis import Redis
from redis.exceptions import RedisError
from sqlalchemy.orm import Session

from app.cache import get_redis, url_cache_key
from app.core.config import settings
from app.database import get_db
from app.services.url_service import (
    URLExpiredError,
    URLNotFoundError,
    get_url,
    record_click,
)

router = APIRouter(tags=["redirects"])
logger = logging.getLogger(__name__)


@router.get("/{code}", include_in_schema=True)
def redirect_to_original_url(
    code: str,
    redirect_status: int = Query(default=302, ge=301, le=302),
    session: Session = Depends(get_db),
    cache: Redis = Depends(get_redis),
) -> RedirectResponse:
    key = url_cache_key(code)
    cache_read_failed = False
    url = None
    try:
        destination = cache.get(key)
    except RedisError:
        logger.warning(
            "Redis cache read failed; resolving URL from PostgreSQL.",
            exc_info=True,
        )
        destination = None
        cache_read_failed = True

    cache_miss = destination is None
    if destination is None:
        try:
            url = get_url(session, code)
        except URLNotFoundError as error:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Short URL not found.",
            ) from error
        destination = url.original_url

    try:
        record_click(session, code)
    except URLExpiredError as error:
        try:
            cache.delete(key)
        except RedisError:
            logger.warning(
                "Redis cache invalidation failed for an expired URL.",
                exc_info=True,
            )
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="This short URL has expired.",
        ) from error
    except URLNotFoundError as error:
        try:
            cache.delete(key)
        except RedisError:
            logger.warning(
                "Redis cache invalidation failed for an unknown URL.",
                exc_info=True,
            )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Short URL not found.",
        ) from error

    if cache_miss and not cache_read_failed:
        try:
            ttl = settings.url_cache_ttl_seconds
            if url is not None and url.expires_at is not None:
                expires_at = url.expires_at
                if expires_at.tzinfo is None:
                    expires_at = expires_at.replace(tzinfo=timezone.utc)
                remaining_seconds = math.ceil(
                    (expires_at - datetime.now(timezone.utc)).total_seconds()
                )
                ttl = min(ttl, max(1, remaining_seconds))
            cache.setex(key, ttl, destination)
        except RedisError:
            logger.warning(
                "Redis cache write failed; serving URL from PostgreSQL.",
                exc_info=True,
            )

    return RedirectResponse(
        url=destination,
        status_code=redirect_status,
    )
