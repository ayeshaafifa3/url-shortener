from datetime import datetime, time, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import String, cast, func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database import get_db
from app.models import URL, URLClick
from app.schemas import (
    AnalyticsPoint,
    PopularURL,
    URLAnalytics,
    URLAnalyticsOverview,
)
from app.services.url_service import URLNotFoundError, get_url

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


def _daily_clicks(
    session: Session,
    days: int,
    url_id: int | None = None,
) -> list[AnalyticsPoint]:
    today = datetime.now(timezone.utc).date()
    first_day = today - timedelta(days=days - 1)
    start = datetime.combine(first_day, time.min, tzinfo=timezone.utc)

    statement = (
        select(cast(func.date(URLClick.clicked_at), String), func.count(URLClick.id))
        .where(URLClick.clicked_at >= start)
        .group_by(func.date(URLClick.clicked_at))
        .order_by(func.date(URLClick.clicked_at))
    )
    if url_id is not None:
        statement = statement.where(URLClick.url_id == url_id)

    counts_by_day = {
        str(day): count for day, count in session.execute(statement).all()
    }
    return [
        AnalyticsPoint(
            date=(first_day + timedelta(days=offset)).isoformat(),
            clicks=counts_by_day.get(
                (first_day + timedelta(days=offset)).isoformat(),
                0,
            ),
        )
        for offset in range(days)
    ]


@router.get("", response_model=URLAnalyticsOverview)
def get_overall_analytics(
    days: int = Query(default=7, ge=1, le=90),
    session: Session = Depends(get_db),
) -> URLAnalyticsOverview:
    total_urls = session.scalar(select(func.count(URL.id)))
    total_clicks = session.scalar(select(func.coalesce(func.sum(URL.click_count), 0)))

    popular_rows = session.execute(
        select(URL)
        .order_by(URL.click_count.desc(), URL.created_at.desc())
        .limit(5)
    ).scalars()
    base_url = settings.public_base_url.rstrip("/")
    popular_urls = [
        PopularURL(
            short_code=url.short_code,
            short_url=f"{base_url}/{url.short_code}",
            original_url=url.original_url,
            created_at=url.created_at,
            expires_at=url.expires_at,
            click_count=url.click_count,
        )
        for url in popular_rows
    ]

    return URLAnalyticsOverview(
        total_urls=total_urls or 0,
        total_clicks=total_clicks or 0,
        days=days,
        daily_clicks=_daily_clicks(session, days),
        most_visited=popular_urls,
    )


@router.get("/{code}", response_model=URLAnalytics)
def get_url_analytics(
    code: str,
    days: int = Query(default=7, ge=1, le=90),
    session: Session = Depends(get_db),
) -> URLAnalytics:
    try:
        url = get_url(session, code)
    except URLNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Short URL not found.",
        ) from error

    base_url = settings.public_base_url.rstrip("/")
    return URLAnalytics(
        short_code=url.short_code,
        short_url=f"{base_url}/{url.short_code}",
        original_url=url.original_url,
        created_at=url.created_at,
        expires_at=url.expires_at,
        click_count=url.click_count,
        days=days,
        daily_clicks=_daily_clicks(session, days, url.id),
    )
