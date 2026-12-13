"""Shared pytest fixtures using real PostgreSQL, a fake Clock, and FastAPI TestClient."""

import os
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from app.clock import Clock, get_clock
from app.config import get_settings
from app.db import create_engine_from_url, get_session
from app.main import app
from app.models import Base


class FakeClock:
    """Controllable Clock implementation for deterministic time and expiry tests."""

    def __init__(self, initial: datetime | None = None) -> None:
        self._now = initial or datetime(2026, 12, 14, 10, 0, tzinfo=UTC)

    def now(self) -> datetime:
        """Return the current controlled UTC timestamp."""
        return self._now

    def advance(self, delta: timedelta) -> datetime:
        """Advance the clock forward by delta and return the updated time."""
        self._now = self._now + delta
        return self._now

    def set(self, value: datetime) -> None:
        """Set the clock to an explicit timezone-aware UTC datetime."""
        self._now = value


@pytest.fixture(scope="session")
def pg_engine() -> Iterator[Engine]:
    """Provide a SQLAlchemy engine connected to a real PostgreSQL instance."""
    database_url = os.environ.get("TEST_DATABASE_URL") or get_settings().database_url
    engine = create_engine_from_url(database_url)
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    Base.metadata.create_all(engine)
    try:
        yield engine
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


@pytest.fixture()
def db_session(pg_engine: Engine) -> Iterator[Session]:
    """Yield a real-Postgres session wrapped in a rolled-back transaction per test."""
    connection = pg_engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture()
def fake_clock() -> FakeClock:
    """Provide a deterministic controllable clock."""
    return FakeClock()


@pytest.fixture()
def client(db_session: Session, fake_clock: FakeClock) -> Iterator[TestClient]:
    """Provide a FastAPI TestClient wired to real Postgres and the fake Clock."""

    def _override_session() -> Iterator[Session]:
        yield db_session

    def _override_clock() -> Clock:
        return fake_clock

    app.dependency_overrides[get_session] = _override_session
    app.dependency_overrides[get_clock] = _override_clock
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
