"""Applies the numbered SQL migrations in this folder."""

import logging
from pathlib import Path

import psycopg

from stream_1.common.db import connect

logger = logging.getLogger(__name__)

MIGRATIONS_DIR = Path(__file__).parent

# Any fixed number works, as long as every migration runner uses the same one
ADVISORY_LOCK_ID = 3407001


def migration_files(directory: Path = MIGRATIONS_DIR) -> list[Path]:
    """List the migration files in name order."""
    return sorted(directory.glob("*.sql"), key=lambda path: path.name)


def migrate(url: str | None = None, directory: Path = MIGRATIONS_DIR) -> list[str]:
    """Apply new migrations and return their file names. Without a URL, use the main database."""
    # Autocommit, so that each transaction block below really is its own transaction.
    # The lock belongs to the session: it covers all files and ends with the connection.
    with connect(url, autocommit=True) as conn:
        conn.execute("SELECT pg_advisory_lock(%s)", (ADVISORY_LOCK_ID,))
        done = _applied_filenames(conn)
        new_files = [path for path in migration_files(directory) if path.name not in done]
        for path in new_files:
            _apply(conn, path)
    logger.info("migrate: %d new, %d already applied", len(new_files), len(done))
    return [path.name for path in new_files]


def _applied_filenames(conn: psycopg.Connection) -> set[str]:
    """Read the recorded file names; an empty database has no table yet."""
    if conn.execute("SELECT to_regclass('schema_migrations')").fetchone() == (None,):
        return set()
    return {name for (name,) in conn.execute("SELECT filename FROM schema_migrations")}


def _apply(conn: psycopg.Connection, path: Path) -> None:
    """Run one file and record it, in a single transaction."""
    logger.info("migrate: applying %s", path.name)
    with conn.transaction():
        conn.execute(path.read_bytes())
        conn.execute("INSERT INTO schema_migrations (filename) VALUES (%s)", (path.name,))
