"""The promote command: make a version the active one, or roll back to a retired one."""

import psycopg

from stream_1.common.db import connect
from stream_1.pipeline.versions import read_active, version_exists


class PromoteError(RuntimeError):
    """The version cannot be promoted."""


def promote(model_version_id: str, *, url: str | None = None) -> bool:
    """Swap the active version in one transaction. Returns False if it was already active."""
    with connect(url) as conn:
        if not version_exists(conn, model_version_id):
            raise PromoteError(f"unknown model version: {model_version_id}")
        active = read_active(conn).model_version_id
        if active == model_version_id:
            print(f"promote: {model_version_id} is already active, nothing changed")
            return False
        for version in (active, model_version_id):
            _print_metrics(conn, version)
        # The old version first: the database allows only one active row
        conn.execute(
            "UPDATE model_versions SET status = 'retired' WHERE model_version_id = %s", (active,)
        )
        conn.execute(
            "UPDATE model_versions SET status = 'active' WHERE model_version_id = %s",
            (model_version_id,),
        )
    print(f"promote: {model_version_id} is active, {active} is retired")
    return True


def _print_metrics(conn: psycopg.Connection, version: str) -> None:
    """Print the newest matured_12m window. For the human sign-off; it never blocks."""
    rows = conn.execute(
        "SELECT window_label, metric, value FROM evaluation_results"
        " WHERE model_version_id = %(id)s AND window_label = ("
        "  SELECT max(window_label) FROM evaluation_results WHERE model_version_id = %(id)s"
        "  AND window_label ~ '^matured_12m_to_[0-9]{4}-[0-9]{2}$') ORDER BY metric",
        {"id": version},
    ).fetchall()
    print(f"{version}: {rows[0][0] if rows else 'no matured_12m metrics yet'}")
    for _, metric, value in rows:
        print(f"  {metric}: {'null' if value is None else round(value, 4)}")
