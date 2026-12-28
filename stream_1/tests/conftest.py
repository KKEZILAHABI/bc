"""Test database fixtures. Tests use only TEST_DATABASE_URL, never the main database."""

from collections.abc import Iterator

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from stream_1.api.main import app
from stream_1.api.routes import get_connection
from stream_1.common.db import connect
from stream_1.common.settings import get_settings
from stream_1.db.migrations.runner import migrate


def _target(url: str) -> tuple[str, str, str]:
    """Return host, port and database name, so that two spellings of one database match."""
    parts = conninfo_to_dict(url)
    return (
        str(parts.get("host", "")),
        str(parts.get("port", "5432")),
        str(parts.get("dbname") or parts.get("user", "")),
    )


def checked_test_url(main_url: str, test_url: str | None) -> str:
    """Return the test URL, or refuse if it is missing or points at the main database."""
    if not test_url:
        raise RuntimeError("TEST_DATABASE_URL is not set")
    if _target(main_url) == _target(test_url):
        raise RuntimeError("TEST_DATABASE_URL and DATABASE_URL are the same database")
    return test_url


def _create_if_needed(url: str) -> None:
    """Create the test database through the server's maintenance database."""
    name = conninfo_to_dict(url)["dbname"]
    with connect(make_conninfo(url, dbname="postgres"), autocommit=True) as conn:
        if conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (name,)).fetchone() is None:
            conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(str(name))))


def _drop_tables(url: str) -> None:
    """Empty the test database."""
    with connect(url) as conn:
        conn.execute("DROP SCHEMA public CASCADE")
        conn.execute("CREATE SCHEMA public")


@pytest.fixture(scope="session")
def database_url() -> str:
    """URL of the test database, with its tables rebuilt from the migrations."""
    settings = get_settings()
    url = checked_test_url(settings.database_url, settings.test_database_url)
    _create_if_needed(url)
    _drop_tables(url)
    migrate(url)
    return url


@pytest.fixture
def db(database_url: str) -> Iterator[psycopg.Connection]:
    """A connection to the test database whose changes are rolled back after the test."""
    conn = connect(database_url)
    try:
        yield conn
    finally:
        conn.rollback()
        conn.close()


@pytest.fixture
def client(db: psycopg.Connection) -> Iterator[TestClient]:
    """The API on the test database, seeing the uncommitted rows of db."""
    app.dependency_overrides[get_connection] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def empty_database_url(database_url: str) -> Iterator[str]:
    """URL of the test database without tables; they are rebuilt after the test."""
    _drop_tables(database_url)
    yield database_url
    _drop_tables(database_url)
    migrate(database_url)


@pytest.fixture
def fresh_database_url(empty_database_url: str) -> str:
    """URL of the test database with empty tables, for code that commits."""
    migrate(empty_database_url)
    return empty_database_url


@pytest.fixture
def pipeline_url(fresh_database_url: str, monkeypatch: pytest.MonkeyPatch) -> Iterator[str]:
    """Empty tables that are also the main database of the commands, with stubs and pinned data."""
    monkeypatch.setenv("DATABASE_URL", fresh_database_url)
    monkeypatch.setenv("DATA_SOURCE", "pinned")
    monkeypatch.setenv("STREAM2_IMPL", "stub")
    monkeypatch.setenv("STREAM3_IMPL", "stub")
    monkeypatch.setenv("GIT_SHA", "test")
    get_settings.cache_clear()
    yield fresh_database_url
    monkeypatch.undo()
    get_settings.cache_clear()


@pytest.fixture
def admin_api_key(monkeypatch: pytest.MonkeyPatch) -> Iterator[str]:
    """Enable the admin calls with a key that is used only in tests."""
    key = "test-admin-key"
    monkeypatch.setenv("ADMIN_API_KEY", key)
    get_settings.cache_clear()
    yield key
    monkeypatch.undo()
    get_settings.cache_clear()
