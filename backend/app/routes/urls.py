import logging

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from redis import Redis
from redis.exceptions import RedisError
from sqlalchemy.orm import Session

from app.cache import get_redis, url_cache_key
from app.core.config import settings
from app.core.rate_limit import enforce_url_creation_rate_limit
from app.database import get_db
from app.models import URL
from app.schemas import URLCreate, URLResponse
from app.services.url_service import (
    ShortCodeConflictError,
    URLNotFoundError,
    create_url,
    delete_url,
    get_url,
    list_urls,
)

router = APIRouter(prefix="/api/urls", tags=["urls"])
logger = logging.getLogger(__name__)


def _to_response(url: URL) -> URLResponse:
    base_url = settings.public_base_url.rstrip("/")
    return URLResponse(
        id=url.id,
        original_url=url.original_url,
        short_code=url.short_code,
        short_url=f"{base_url}/{url.short_code}",
        created_at=url.created_at,
        expires_at=url.expires_at,
        click_count=url.click_count,
    )


@router.post(
    "",
    response_model=URLResponse,
    status_code=status.HTTP_201_CREATED,
    responses={status.HTTP_200_OK: {"model": URLResponse}},
)
def create_short_url(
    payload: URLCreate,
    response: Response,
    session: Session = Depends(get_db),
    _rate_limit: None = Depends(enforce_url_creation_rate_limit),
) -> URLResponse:
    try:
        url, created = create_url(
            session,
            str(payload.original_url),
            payload.custom_code,
            payload.expires_in_days,
        )
    except ShortCodeConflictError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

    if not created:
        response.status_code = status.HTTP_200_OK
    return _to_response(url)


@router.get("", response_model=list[URLResponse])
def get_urls(
    session: Session = Depends(get_db),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[URLResponse]:
    return [_to_response(url) for url in list_urls(session, limit, offset)]


@router.get("/{code}", response_model=URLResponse)
def get_url_details(
    code: str,
    session: Session = Depends(get_db),
) -> URLResponse:
    try:
        url = get_url(session, code)
    except URLNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Short URL not found.",
        ) from error
    return _to_response(url)


@router.delete("/{code}", status_code=status.HTTP_204_NO_CONTENT)
def delete_short_url(
    code: str,
    session: Session = Depends(get_db),
    cache: Redis = Depends(get_redis),
) -> Response:
    try:
        cache.delete(url_cache_key(code))
    except RedisError as error:
        logger.warning(
            "Redis cache invalidation failed; URL deletion was not performed.",
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Cache is unavailable; the URL was not deleted.",
        ) from error

    try:
        delete_url(session, code)
    except URLNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Short URL not found.",
        ) from error
    return Response(status_code=status.HTTP_204_NO_CONTENT)
