from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import URL


@pytest.fixture
def db_session() -> Iterator[Session]:
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=test_engine)
    with Session(test_engine) as session:
        yield session
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


def test_url_is_persisted_with_database_defaults(db_session: Session) -> None:
    url = URL(
        original_url="https://example.com/page",
        short_code="abc123",
    )
    db_session.add(url)
    db_session.commit()

    stored_url = db_session.scalar(select(URL).where(URL.short_code == "abc123"))

    assert stored_url is not None
    assert stored_url.id is not None
    assert stored_url.created_at is not None
    assert stored_url.click_count == 0
    assert stored_url.expires_at is None


def test_short_code_must_be_unique(db_session: Session) -> None:
    db_session.add_all(
        [
            URL(original_url="https://example.com/one", short_code="abc123"),
            URL(original_url="https://example.com/two", short_code="abc123"),
        ]
    )

    with pytest.raises(IntegrityError):
        db_session.commit()
