import os

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("API_KEY", "test-api-secret")


@pytest.fixture
def client(tmp_path, monkeypatch):
    db = tmp_path / "db.sqlite3"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db}")

    from app.config import get_settings

    get_settings.cache_clear()

    from app.database import Base, get_engine, reset_engine

    reset_engine()
    Base.metadata.create_all(bind=get_engine())

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client

    reset_engine()
    get_settings.cache_clear()


@pytest.fixture
def headers() -> dict[str, str]:
    return {"X-API-Key": os.environ["API_KEY"]}
