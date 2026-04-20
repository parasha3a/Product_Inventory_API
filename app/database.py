from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    """Базовый класс моделей SQLAlchemy 2.0."""


_engine = None
_SessionLocal = None


def _build_engine_url() -> str:
    return get_settings().database_url


def get_engine():
    """Ленивое создание engine (удобно для тестов с другим DATABASE_URL)."""
    global _engine  # noqa: PLW0603
    if _engine is None:
        url = _build_engine_url()
        connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
        _engine = create_engine(url, connect_args=connect_args)
    return _engine


def get_session_local():
    global _SessionLocal  # noqa: PLW0603
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=get_engine())
    return _SessionLocal


def get_db() -> Generator[Session, None, None]:
    SessionLocal = get_session_local()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def reset_engine() -> None:
    """Сбросить engine (тесты)."""
    global _engine, _SessionLocal  # noqa: PLW0603
    if _engine is not None:
        _engine.dispose()
        _engine = None
    _SessionLocal = None
