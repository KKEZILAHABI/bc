"""The migration runner, the generated schema copy and the test database guard."""

import threading
from pathlib import Path

import psycopg
import pytest

from stream_1.common.db import connect
from stream_1.db.migrations.runner import ADVISORY_LOCK_ID, migrate, migration_files
from stream_1.db.migrations.schema_copy import SCHEMA_FILE, joined_migrations
from stream_1.tests.conftest import checked_test_url

TABLES = {
    "markets",
    "prices_monthly",
    "pipeline_runs",
    "model_versions",
    "predictions",
    "unscored_markets",
    "outcomes",
    "evaluation_results",
    "data_health",
    "schema_migrations",
}


def _table_names(url: str) -> set[str]:
    with connect(url) as conn:
        rows = conn.execute("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
        return {name for (name,) in rows}


def _snapshot(url: str) -> list[list[tuple]]:
    """Everything a migration could change: columns, constraints, indexes and rows."""
    queries = [
        "SELECT table_name, column_name, data_type, is_nullable, column_default"
        " FROM information_schema.columns WHERE table_schema = 'public' ORDER BY 1, 2",
        "SELECT conrelid::regclass::text, conname, pg_get_constraintdef(oid)"
        " FROM pg_constraint WHERE connamespace = 'public'::regnamespace ORDER BY 1, 2",
        "SELECT indexname, indexdef FROM pg_indexes WHERE schemaname = 'public' ORDER BY 1",
        *(f"SELECT t::text FROM {table} t ORDER BY 1" for table in sorted(TABLES)),
    ]
    with connect(url) as conn:
        return [conn.execute(query).fetchall() for query in queries]


def test_creates_every_contract_table(database_url: str) -> None:
    assert _table_names(database_url) == TABLES


def test_migrating_twice_changes_nothing(empty_database_url: str) -> None:
    assert migrate(empty_database_url) == [path.name for path in migration_files()]
    before = _snapshot(empty_database_url)
    assert migrate(empty_database_url) == []
    assert _snapshot(empty_database_url) == before


def test_applies_only_new_files_in_name_order(empty_database_url: str, tmp_path: Path) -> None:
    first = migration_files()[0]
    (tmp_path / first.name).write_bytes(first.read_bytes())
    assert migrate(empty_database_url, tmp_path) == [first.name]

    (tmp_path / "9002_b.sql").write_text("ALTER TABLE extra ADD COLUMN b integer;")
    (tmp_path / "9001_a.sql").write_text("CREATE TABLE extra (a integer);")
    assert migrate(empty_database_url, tmp_path) == ["9001_a.sql", "9002_b.sql"]


def test_failed_file_is_rolled_back_and_not_recorded(
    empty_database_url: str, tmp_path: Path
) -> None:
    first = migration_files()[0]
    (tmp_path / first.name).write_bytes(first.read_bytes())
    (tmp_path / "9001_bad.sql").write_text("CREATE TABLE extra (a integer); SELECT 1 / 0;")
    with pytest.raises(psycopg.errors.DivisionByZero):
        migrate(empty_database_url, tmp_path)

    assert _table_names(empty_database_url) == TABLES
    with connect(empty_database_url) as conn:
        recorded = conn.execute("SELECT filename FROM schema_migrations").fetchall()
    assert recorded == [(first.name,)]


def test_waits_for_the_advisory_lock(empty_database_url: str) -> None:
    worker = threading.Thread(target=migrate, args=(empty_database_url,), daemon=True)
    with connect(empty_database_url, autocommit=True) as holder:
        holder.execute("SELECT pg_advisory_lock(%s)", (ADVISORY_LOCK_ID,))
        worker.start()
        worker.join(timeout=1)
        assert worker.is_alive()
        assert _table_names(empty_database_url) == set()
    worker.join(timeout=30)
    assert not worker.is_alive()
    assert _table_names(empty_database_url) == TABLES


def test_schema_copy_matches_the_migrations() -> None:
    assert SCHEMA_FILE.read_text(encoding="utf-8") == joined_migrations(), (
        "Run: python -m stream_1.db.migrations.schema_copy"
    )


@pytest.mark.parametrize(
    "test_url",
    [
        "postgresql://u:p@db:5432/maize",
        "postgresql://u:p@db/maize",
        "postgresql://other:p@db:5432/maize?connect_timeout=5",
        "",
        None,
    ],
)
def test_refuses_the_main_database(test_url: str | None) -> None:
    with pytest.raises(RuntimeError):
        checked_test_url("postgresql://u:p@db:5432/maize", test_url)
