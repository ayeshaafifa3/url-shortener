from datetime import datetime

from pydantic import BaseModel, Field, HttpUrl, field_validator

from app.core.config import settings


class URLCreate(BaseModel):
    original_url: HttpUrl
    custom_code: str | None = Field(
        default=None,
        min_length=1,
        max_length=16,
        pattern=r"^[0-9A-Za-z]+$",
    )
    expires_in_days: int | None = Field(default=None, ge=1)

    @field_validator("expires_in_days")
    @classmethod
    def validate_expiration_limit(cls, value: int | None) -> int | None:
        if value is not None and value > settings.max_url_expiration_days:
            raise ValueError(
                f"Expiration cannot exceed {settings.max_url_expiration_days} days."
            )
        return value


class URLResponse(BaseModel):
    id: int
    original_url: str
    short_code: str
    short_url: str
    created_at: datetime
    expires_at: datetime | None
    click_count: int


class AnalyticsPoint(BaseModel):
    date: str
    clicks: int


class PopularURL(BaseModel):
    short_code: str
    short_url: str
    original_url: str
    created_at: datetime
    expires_at: datetime | None
    click_count: int


class URLAnalyticsOverview(BaseModel):
    total_urls: int
    total_clicks: int
    days: int
    daily_clicks: list[AnalyticsPoint]
    most_visited: list[PopularURL]


class URLAnalytics(PopularURL):
    days: int
    daily_clicks: list[AnalyticsPoint]
