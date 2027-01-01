"""Shared pytest fixtures using an isolated temporary SQLite database per test."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.database.session import Base, get_engine, get_session_factory, init_engine
from app.main import create_app
from app.services.seed import ensure_core_defaults, seed_demo_data


@pytest.fixture()
def temp_db_url(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> str:
    db_file = tmp_path / "test_budgetflow.db"
    url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setenv("BUDGETFLOW_API_KEY", "")
    get_settings.cache_clear()
    yield url
    get_settings.cache_clear()


@pytest.fixture()
def db_session(temp_db_url: str) -> Generator:
    init_engine(temp_db_url)
    Base.metadata.create_all(bind=get_engine())
    session = get_session_factory()()
    ensure_core_defaults(session)
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(temp_db_url: str) -> Generator[TestClient, None, None]:
    app = create_app(database_url=temp_db_url, auto_seed_demo=True)
    with TestClient(app) as tc:
        yield tc


@pytest.fixture()
def seeded_db(db_session):
    seed_demo_data(db_session, force_reset=True)
    return db_session
