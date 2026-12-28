"""Database connections."""

import psycopg

from stream_1.common.settings import get_settings


def connect(url: str | None = None, *, autocommit: bool = False) -> psycopg.Connection:
    """Open a connection, to the main database unless a URL is given.

    Used as a context manager, it commits on success, rolls back on an error, and closes.
    """
    if url is None:
        url = get_settings().database_url
    return psycopg.connect(url, autocommit=autocommit)
