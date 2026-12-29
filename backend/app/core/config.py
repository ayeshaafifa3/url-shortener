from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = "postgresql+psycopg://localhost/url_shortener"
    public_base_url: str = "http://127.0.0.1:8000"
    redis_url: str = "redis://localhost:6379/0"
    url_cache_ttl_seconds: int = Field(default=300, gt=0)
    url_create_rate_limit_per_minute: int = Field(default=10, gt=0)
    rate_limit_window_seconds: int = Field(default=60, gt=0)
    max_url_expiration_days: int = Field(default=365, gt=0)


settings = Settings()
