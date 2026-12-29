from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from redis.exceptions import RedisError
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.cache import get_redis, url_cache_key
from app.core.config import settings
from app.database import Base, get_db
from app.main import app


class FakeRedis:
    def __init__(self) -> None:
        self.values: dict[str, str] = {}
        self.ttl_seconds: dict[str, int] = {}
        self.fail_get = False
        self.fail_set = False
        self.fail_delete = False
        self.fail_eval = False
        self.get_calls = 0
        self.rate_limit_counts: dict[str, int] = {}
        self.rate_limit_ttls: dict[str, int] = {}

    def get(self, key: str) -> str | None:
        self.get_calls += 1
        if self.fail_get:
            raise RedisError("Redis read failed")
        return self.values.get(key)

    def setex(self, key: str, ttl_seconds: int, value: str) -> bool:
        if self.fail_set:
            raise RedisError("Redis write failed")
        self.values[key] = value
        self.ttl_seconds[key] = ttl_seconds
        return True

    def delete(self, key: str) -> int:
        if self.fail_delete:
            raise RedisError("Redis delete failed")
        return int(self.values.pop(key, None) is not None)

    def eval(self, _script: str, _numkeys: int, key: str, ttl: int) -> int:
        if self.fail_eval:
            raise RedisError("Redis rate limiter failed")
        count = self.rate_limit_counts.get(key, 0) + 1
        self.rate_limit_counts[key] = count
        self.rate_limit_ttls.setdefault(key, ttl)
        return count

    def ttl(self, key: str) -> int:
        return self.rate_limit_ttls.get(key, -2)


@pytest.fixture
def fake_cache() -> FakeRedis:
    return FakeRedis()


@pytest.fixture
def client(fake_cache: FakeRedis) -> Iterator[TestClient]:
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(test_engine, "connect")
    def enable_sqlite_foreign_keys(connection, _record) -> None:
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=test_engine)
    test_session_factory = sessionmaker(
        bind=test_engine,
        autoflush=False,
        expire_on_commit=False,
    )

    def override_get_db() -> Iterator[Session]:
        with test_session_factory() as session:
            yield session

    def override_get_redis() -> FakeRedis:
        return fake_cache

    previous_overrides = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_redis] = override_get_redis
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous_overrides)
        Base.metadata.drop_all(bind=test_engine)
        test_engine.dispose()


def test_create_list_detail_and_redirect_url(client: TestClient) -> None:
    response = client.post(
        "/api/urls",
        json={"original_url": "https://example.com/a/page"},
    )

    assert response.status_code == 201
    created = response.json()
    assert created["short_code"] == "000001"
    assert created["short_url"] == "http://127.0.0.1:8000/000001"

    listed = client.get("/api/urls")
    assert listed.status_code == 200
    assert [url["short_code"] for url in listed.json()] == ["000001"]

    details = client.get("/api/urls/000001")
    assert details.status_code == 200
    assert details.json()["original_url"] == "https://example.com/a/page"

    redirect = client.get("/000001", follow_redirects=False)
    assert redirect.status_code == 302
    assert redirect.headers["location"] == "https://example.com/a/page"

    permanent_redirect = client.get(
        "/000001?redirect_status=301",
        follow_redirects=False,
    )
    assert permanent_redirect.status_code == 301
    assert client.get("/api/urls/000001").json()["click_count"] == 2


def test_redirect_caches_mapping_and_uses_configured_ttl(
    client: TestClient,
    fake_cache: FakeRedis,
) -> None:
    created = client.post(
        "/api/urls",
        json={"original_url": "https://example.com/cached"},
    )
    code = created.json()["short_code"]

    first_redirect = client.get(f"/{code}", follow_redirects=False)
    key = url_cache_key(code)

    assert first_redirect.status_code == 302
    assert fake_cache.values[key] == "https://example.com/cached"
    assert fake_cache.ttl_seconds[key] == settings.url_cache_ttl_seconds

    get_calls_before_hit = fake_cache.get_calls
    cached_redirect = client.get(f"/{code}", follow_redirects=False)
    assert cached_redirect.headers["location"] == "https://example.com/cached"
    assert fake_cache.get_calls == get_calls_before_hit + 1
    assert client.get(f"/api/urls/{code}").json()["click_count"] == 2


def test_analytics_reports_totals_popular_urls_and_click_history(
    client: TestClient,
) -> None:
    first = client.post(
        "/api/urls",
        json={"original_url": "https://example.com/first"},
    ).json()
    second = client.post(
        "/api/urls",
        json={"original_url": "https://example.com/second"},
    ).json()

    for _ in range(2):
        client.get(f"/{first['short_code']}", follow_redirects=False)
    client.get(f"/{second['short_code']}", follow_redirects=False)

    overview = client.get("/api/analytics?days=7")

    assert overview.status_code == 200
    overview_data = overview.json()
    assert overview_data["total_urls"] == 2
    assert overview_data["total_clicks"] == 3
    assert len(overview_data["daily_clicks"]) == 7
    assert overview_data["daily_clicks"][-1]["clicks"] == 3
    assert overview_data["most_visited"][0]["short_code"] == first["short_code"]
    assert overview_data["most_visited"][0]["click_count"] == 2

    details = client.get(f"/api/analytics/{first['short_code']}?days=3")
    assert details.status_code == 200
    assert details.json()["click_count"] == 2
    assert len(details.json()["daily_clicks"]) == 3
    assert details.json()["daily_clicks"][-1]["clicks"] == 2


def test_analytics_validates_range_and_unknown_url(client: TestClient) -> None:
    assert client.get("/api/analytics?days=0").status_code == 422
    assert client.get("/api/analytics/unknown").status_code == 404


def test_redirect_falls_back_to_database_when_redis_read_fails(
    client: TestClient,
    fake_cache: FakeRedis,
    caplog: pytest.LogCaptureFixture,
) -> None:
    created = client.post(
        "/api/urls",
        json={"original_url": "https://example.com/redis-down"},
    )
    code = created.json()["short_code"]
    fake_cache.fail_get = True

    response = client.get(f"/{code}", follow_redirects=False)

    assert response.status_code == 302
    assert response.headers["location"] == "https://example.com/redis-down"
    assert "Redis cache read failed" in caplog.text


def test_redirect_still_succeeds_when_cache_write_fails(
    client: TestClient,
    fake_cache: FakeRedis,
    caplog: pytest.LogCaptureFixture,
) -> None:
    created = client.post(
        "/api/urls",
        json={"original_url": "https://example.com/cache-write-failed"},
    )
    fake_cache.fail_set = True

    response = client.get(
        f"/{created.json()['short_code']}",
        follow_redirects=False,
    )

    assert response.status_code == 302
    assert response.headers["location"] == "https://example.com/cache-write-failed"
    assert "Redis cache write failed" in caplog.text


def test_duplicate_destination_reuses_existing_code(client: TestClient) -> None:
    payload = {"original_url": "https://example.com/same"}
    first = client.post("/api/urls", json=payload)
    second = client.post("/api/urls", json=payload)

    assert first.status_code == 201
    assert second.status_code == 200
    assert second.json()["short_code"] == first.json()["short_code"]
    assert len(client.get("/api/urls").json()) == 1


def test_custom_code_and_code_conflict(client: TestClient) -> None:
    response = client.post(
        "/api/urls",
        json={
            "original_url": "https://example.com/custom",
            "custom_code": "myCode7",
        },
    )
    conflict = client.post(
        "/api/urls",
        json={
            "original_url": "https://example.com/other",
            "custom_code": "myCode7",
        },
    )

    assert response.status_code == 201
    assert response.json()["short_code"] == "myCode7"
    assert conflict.status_code == 409


def test_expiration_is_stored_and_invalid_periods_are_rejected(
    client: TestClient,
) -> None:
    response = client.post(
        "/api/urls",
        json={
            "original_url": "https://example.com/expires",
            "expires_in_days": 7,
        },
    )
    assert response.status_code == 201
    assert response.json()["expires_at"] is not None

    assert client.post(
        "/api/urls",
        json={
            "original_url": "https://example.com/zero-days",
            "expires_in_days": 0,
        },
    ).status_code == 422
    assert client.post(
        "/api/urls",
        json={
            "original_url": "https://example.com/too-many-days",
            "expires_in_days": settings.max_url_expiration_days + 1,
        },
    ).status_code == 422


def test_expired_url_returns_gone_and_evicts_its_cache(
    client: TestClient,
    fake_cache: FakeRedis,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from datetime import datetime, timedelta, timezone

    from app.services import url_service

    created = client.post(
        "/api/urls",
        json={
            "original_url": "https://example.com/already-expired",
            "expires_in_days": 1,
        },
    ).json()
    code = created["short_code"]
    key = url_cache_key(code)
    assert client.get(f"/{code}", follow_redirects=False).status_code == 302
    assert key in fake_cache.values

    real_datetime = datetime

    class FutureDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return real_datetime.now(tz) + timedelta(days=2)

    monkeypatch.setattr(url_service, "datetime", FutureDateTime)
    response = client.get(f"/{code}", follow_redirects=False)

    assert response.status_code == 410
    assert key not in fake_cache.values
    assert client.get(f"/api/urls/{code}").json()["click_count"] == 1


def test_url_creation_rate_limit_returns_429_and_retry_after(
    client: TestClient,
    fake_cache: FakeRedis,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "url_create_rate_limit_per_minute", 2)

    for index in range(2):
        response = client.post(
            "/api/urls",
            json={"original_url": f"https://example.com/rate-limit-{index}"},
        )
        assert response.status_code == 201

    limited = client.post(
        "/api/urls",
        json={"original_url": "https://example.com/rate-limit-blocked"},
    )

    assert limited.status_code == 429
    assert limited.headers["retry-after"] == str(
        settings.rate_limit_window_seconds
    )


def test_url_creation_requires_redis_rate_limiter(
    client: TestClient,
    fake_cache: FakeRedis,
) -> None:
    fake_cache.fail_eval = True

    response = client.post(
        "/api/urls",
        json={"original_url": "https://example.com/rate-limit-unavailable"},
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "URL creation is temporarily unavailable."


@pytest.mark.parametrize(
    "original_url",
    ["javascript:alert(1)", "file:///C:/Windows/win.ini", "not-a-url"],
)
def test_create_rejects_unsafe_or_invalid_urls(
    client: TestClient,
    original_url: str,
) -> None:
    response = client.post("/api/urls", json={"original_url": original_url})

    assert response.status_code == 422


def test_delete_url_invalidates_cache_and_unknown_codes_return_not_found(
    client: TestClient,
    fake_cache: FakeRedis,
) -> None:
    created = client.post(
        "/api/urls",
        json={"original_url": "https://example.com/delete"},
    )
    code = created.json()["short_code"]
    client.get(f"/{code}", follow_redirects=False)

    deleted = client.delete(f"/api/urls/{code}")

    assert deleted.status_code == 204
    assert url_cache_key(code) not in fake_cache.values
    assert client.get("/api/analytics").json()["total_clicks"] == 0
    assert client.get(f"/api/urls/{code}").status_code == 404
    assert client.get(f"/{code}").status_code == 404
    assert client.delete("/api/urls/unknown").status_code == 404


def test_delete_does_not_remove_url_when_cache_invalidation_fails(
    client: TestClient,
    fake_cache: FakeRedis,
) -> None:
    created = client.post(
        "/api/urls",
        json={"original_url": "https://example.com/delete-cache-failure"},
    )
    code = created.json()["short_code"]
    fake_cache.fail_delete = True

    response = client.delete(f"/api/urls/{code}")

    assert response.status_code == 503
    assert client.get(f"/api/urls/{code}").status_code == 200
