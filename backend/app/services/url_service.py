from datetime import datetime, timedelta, timezone
from hashlib import sha256
from uuid import uuid4

from sqlalchemy import or_, select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import URL, URLClick
from app.utils.base62 import encode_base62


class ShortCodeConflictError(Exception):
    pass


class URLNotFoundError(Exception):
    pass


class URLExpiredError(Exception):
    pass


def _lock_destination(session: Session, original_url: str) -> None:
    if session.get_bind().dialect.name == "postgresql":
        lock_key = int.from_bytes(
            sha256(original_url.encode("utf-8")).digest()[:8],
            byteorder="big",
            signed=True,
        )
        session.execute(
            text("SELECT pg_advisory_xact_lock(:lock_key)"),
            {"lock_key": lock_key},
        )


def create_url(
    session: Session,
    original_url: str,
    custom_code: str | None = None,
    expires_in_days: int | None = None,
) -> tuple[URL, bool]:
    expires_at = (
        datetime.now(timezone.utc) + timedelta(days=expires_in_days)
        if expires_in_days is not None
        else None
    )
    try:
        with session.begin():
            _lock_destination(session, original_url)

            existing_url = session.scalar(
                select(URL).where(URL.original_url == original_url)
            )
            if existing_url is not None:
                if custom_code is not None and existing_url.short_code != custom_code:
                    raise ShortCodeConflictError(
                        "This URL already has a different short code."
                    )
                url = existing_url
                created = False
            else:
                if custom_code is not None:
                    code_owner = session.scalar(
                        select(URL.id).where(URL.short_code == custom_code)
                    )
                    if code_owner is not None:
                        raise ShortCodeConflictError(
                            "That short code is already in use."
                        )
                    url = URL(
                        original_url=original_url,
                        short_code=custom_code,
                        expires_at=expires_at,
                    )
                    session.add(url)
                else:
                    url = URL(
                        original_url=original_url,
                        short_code=f"tmp{uuid4().hex[:13]}",
                        expires_at=expires_at,
                    )
                    session.add(url)
                    session.flush()

                    generated_code = encode_base62(url.id)
                    code_owner = session.scalar(
                        select(URL.id).where(
                            URL.short_code == generated_code,
                            URL.id != url.id,
                        )
                    )
                    if code_owner is not None:
                        raise ShortCodeConflictError(
                            "The generated short code is already in use."
                        )
                    url.short_code = generated_code

                session.flush()
                created = True
    except IntegrityError as error:
        session.rollback()
        raise ShortCodeConflictError(
            "The short code is already in use; choose another code and retry."
        ) from error

    if created:
        session.refresh(url)
    return url, created


def list_urls(session: Session, limit: int, offset: int) -> list[URL]:
    statement = (
        select(URL)
        .order_by(URL.created_at.desc(), URL.id.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(session.scalars(statement))


def get_url(session: Session, code: str) -> URL:
    url = session.scalar(select(URL).where(URL.short_code == code))
    if url is None:
        raise URLNotFoundError
    return url


def record_click(session: Session, code: str) -> None:
    now = datetime.now(timezone.utc)
    result = session.execute(
        update(URL)
        .where(
            URL.short_code == code,
            or_(URL.expires_at.is_(None), URL.expires_at > now),
        )
        .values(click_count=URL.click_count + 1)
        .returning(URL.id)
        .execution_options(synchronize_session=False)
    )
    url_id = result.scalar_one_or_none()
    if url_id is None:
        session.rollback()
        expired_url_id = session.scalar(
            select(URL.id).where(
                URL.short_code == code,
                URL.expires_at.is_not(None),
                URL.expires_at <= now,
            )
        )
        session.rollback()
        if expired_url_id is not None:
            raise URLExpiredError
        raise URLNotFoundError

    session.add(URLClick(url_id=url_id))
    session.commit()


def delete_url(session: Session, code: str) -> None:
    with session.begin():
        url = session.scalar(select(URL).where(URL.short_code == code))
        if url is None:
            raise URLNotFoundError
        session.delete(url)
