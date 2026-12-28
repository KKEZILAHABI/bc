"""The database reads behind the GET routes of contract 5."""

from typing import Any

import psycopg
from psycopg.rows import dict_row

from stream_1.api.errors import ApiError
from stream_1.api.models import (
    AccuracyCounts,
    AccuracyResponse,
    AccuracyRow,
    AlertsResponse,
    DataHealthMonth,
    EvaluationResponse,
    HealthResponse,
    Market,
    MarketPricesResponse,
    MetricValue,
    ModelVersion,
    PipelineRun,
    PricePoint,
)
from stream_1.common.months import shift_month
from stream_1.pipeline.evaluate import MAX_ALERTS
from stream_1.pipeline.outcomes import LABEL_MONTHS
from stream_1.pipeline.versions import RULE_VERSION, version_exists

# The derived values of contract 2, from stored rows only.
# sets: one row per version and month, with the number of markets in the set and its K.
# chosen: per month the set of version %(version)s, or the shown set if that is null.
SETS = f"""
WITH sets AS (
    SELECT model_version_id, month, max(pipeline_run_id) AS pipeline_run_id,
           count(*) AS markets, least({MAX_ALERTS}, count(*)) AS k
    FROM (
        SELECT model_version_id, month, pipeline_run_id FROM predictions
        UNION ALL
        SELECT model_version_id, month, pipeline_run_id FROM unscored_markets
    ) AS stored
    GROUP BY model_version_id, month
), chosen AS (
    SELECT DISTINCT ON (month) *
    FROM sets
    WHERE %(version)s::text IS NULL OR model_version_id = %(version)s
    ORDER BY month, (model_version_id = '{RULE_VERSION}'), pipeline_run_id DESC
)
"""


def _rows(conn: psycopg.Connection, sql: str, parameters: Any = None) -> list[dict[str, Any]]:
    """Run a query and return each row as a dict."""
    with conn.cursor(row_factory=dict_row) as cursor:
        return cursor.execute(sql, parameters).fetchall()


def _value(conn: psycopg.Connection, sql: str) -> Any:
    """The single value of a query that always returns one row."""
    row = conn.execute(sql).fetchone()
    assert row is not None
    return row[0]


def _latest_data_month(conn: psycopg.Connection) -> str | None:
    return _value(conn, "SELECT max(month) FROM prices_monthly")


def _latest_scored_month(conn: psycopg.Connection) -> str | None:
    """The newest month with a stored set of any version."""
    return _value(
        conn,
        "SELECT greatest((SELECT max(month) FROM predictions),"
        " (SELECT max(month) FROM unscored_markets))",
    )


def _active_version(conn: psycopg.Connection) -> str | None:
    return _value(
        conn, "SELECT (SELECT model_version_id FROM model_versions WHERE status = 'active')"
    )


def _check_version(conn: psycopg.Connection, model_version_id: str | None) -> None:
    """Raise model_version_not_found for an unknown version. None is allowed."""
    if model_version_id is None:
        return
    # PostgreSQL text cannot hold a NUL character, so no version has one
    if "\x00" in model_version_id or not version_exists(conn, model_version_id):
        raise ApiError("model_version_not_found")


def read_health(conn: psycopg.Connection) -> HealthResponse:
    return HealthResponse(
        status="ok",
        database="ok",
        latest_data_month=_latest_data_month(conn),
        active_model_version_id=_active_version(conn),
    )


def read_markets(conn: psycopg.Connection) -> list[Market]:
    """Every market with a price, sorted by name."""
    rows = _rows(
        conn,
        "SELECT m.market_id, m.name, m.latitude, m.longitude, min(p.month) AS first_month,"
        " max(p.month) AS last_month, count(*) AS months_reported"
        " FROM markets m JOIN prices_monthly p USING (market_id)"
        " GROUP BY m.market_id ORDER BY m.name, m.market_id",
    )
    return [Market(**row) for row in rows]


def read_market_prices(conn: psycopg.Connection, market_id: int) -> MarketPricesResponse:
    """Every calendar month from the first to the last price; null where there is none."""
    market = conn.execute("SELECT name FROM markets WHERE market_id = %s", (market_id,)).fetchone()
    if market is None:
        raise ApiError("market_not_found")
    stored = dict(
        conn.execute(
            "SELECT month, price_kes_per_kg FROM prices_monthly WHERE market_id = %s",
            (market_id,),
        ).fetchall()
    )
    prices = []
    if stored:
        month, last = min(stored), max(stored)
        while month <= last:
            prices.append(PricePoint(month=month, price_kes_per_kg=stored.get(month)))
            month = shift_month(month, 1)
    return MarketPricesResponse(market_id=market_id, name=market[0], unit="KES/kg", prices=prices)


def read_alerts(
    conn: psycopg.Connection, month: str | None, model_version_id: str | None
) -> AlertsResponse:
    """One month's set: the shown set, or that of the given version."""
    _check_version(conn, model_version_id)
    latest = _latest_scored_month(conn)
    month = month or latest
    found = _rows(
        conn,
        SETS + "SELECT c.model_version_id, c.markets, c.k, v.model,"
        " r.trigger = 'backfill' AS replayed"
        " FROM chosen c JOIN model_versions v USING (model_version_id)"
        " JOIN pipeline_runs r USING (pipeline_run_id) WHERE c.month = %(month)s",
        {"version": model_version_id, "month": month},
    )
    if not found:
        raise ApiError("month_not_scored")
    chosen = found[0]
    key = {"version": chosen["model_version_id"], "month": month, "k": chosen["k"]}
    # LEFT JOIN: a missing price must fail loudly, not hide the alert
    alerts = _rows(
        conn,
        "SELECT p.rank, p.market_id, m.name AS market_name, m.latitude, m.longitude,"
        " s.price_kes_per_kg, p.score, p.source"
        " FROM predictions p JOIN markets m USING (market_id)"
        " LEFT JOIN prices_monthly s USING (market_id, month)"
        " WHERE p.model_version_id = %(version)s AND p.month = %(month)s AND p.rank <= %(k)s"
        " ORDER BY p.rank",
        key,
    )
    not_scored = _rows(
        conn,
        "SELECT u.market_id, m.name AS market_name, u.reason"
        " FROM unscored_markets u JOIN markets m USING (market_id)"
        " WHERE u.model_version_id = %(version)s AND u.month = %(month)s"
        " ORDER BY m.name, u.market_id",
        key,
    )
    return AlertsResponse.model_validate(
        {
            "month": month,
            "is_latest": month == latest,
            "latest_data_month": _latest_data_month(conn),
            "k": chosen["k"],
            "markets_reporting": chosen["markets"],
            "alerts_shown": len(alerts),
            "not_scored_count": len(not_scored),
            "model_version_id": chosen["model_version_id"],
            "model": chosen["model"],
            "is_stub": chosen["model"] == "stub",
            "replayed": chosen["replayed"],
            "alerts": alerts,
            "not_scored": not_scored,
        }
    )


def _last_matured_month(conn: psycopg.Connection) -> str | None:
    """The newest data month - 3, or null if no month up to then is scored."""
    latest_data = _latest_data_month(conn)
    if latest_data is None:
        return None
    last = shift_month(latest_data, -LABEL_MONTHS)
    scored = conn.execute(
        "SELECT EXISTS (SELECT 1 FROM predictions WHERE month <= %(last)s)"
        " OR EXISTS (SELECT 1 FROM unscored_markets WHERE month <= %(last)s)",
        {"last": last},
    ).fetchone()
    return last if scored == (True,) else None


def read_accuracy(
    conn: psycopg.Connection, window: int, model_version_id: str | None
) -> AccuracyResponse:
    """The alerts of the last matured months and of every later month, with their outcome."""
    _check_version(conn, model_version_id)
    last_matured = _last_matured_month(conn)
    first = None if last_matured is None else shift_month(last_matured, 1 - window)
    found = _rows(
        conn,
        SETS + "SELECT p.month, p.rank, p.market_id, m.name AS market_name, p.score, p.source,"
        " CASE WHEN o.market_id IS NULL THEN 'pending' WHEN o.label IS NULL THEN 'no_data'"
        "  WHEN o.label = 1 THEN 'spike' ELSE 'no_spike' END AS status,"
        " o.resolved_at, r.trigger = 'backfill' AS replayed"
        " FROM chosen c JOIN predictions p USING (model_version_id, month)"
        " JOIN pipeline_runs r ON r.pipeline_run_id = c.pipeline_run_id"
        " JOIN markets m ON m.market_id = p.market_id"
        " LEFT JOIN outcomes o ON o.market_id = p.market_id AND o.month = p.month"
        " WHERE p.rank <= c.k AND (%(first)s::text IS NULL OR p.month >= %(first)s)"
        " ORDER BY p.month DESC, p.rank",
        {"version": model_version_id, "first": first},
    )
    rows = [AccuracyRow(**row) for row in found]
    statuses = [row.status for row in rows]
    return AccuracyResponse(
        window=window,
        first_month=first,
        last_matured_month=last_matured,
        latest_month=_latest_scored_month(conn),
        counts=AccuracyCounts(
            alerts=len(rows),
            spike=statuses.count("spike"),
            no_spike=statuses.count("no_spike"),
            pending=statuses.count("pending"),
            no_data=statuses.count("no_data"),
        ),
        rows=rows,
    )


def read_evaluation(conn: psycopg.Connection, model_version_id: str | None) -> EvaluationResponse:
    """Every stored metric of a version, by default the active one."""
    _check_version(conn, model_version_id)
    version = model_version_id or _active_version(conn)
    if version is None:
        raise ApiError("model_version_not_found", "No model version is active")
    rows = _rows(
        conn,
        "SELECT window_label, metric, value FROM evaluation_results"
        " WHERE model_version_id = %s ORDER BY window_label, metric",
        (version,),
    )
    return EvaluationResponse(
        model_version_id=version, results=[MetricValue(**row) for row in rows]
    )


def read_data_health(conn: psycopg.Connection) -> list[DataHealthMonth]:
    """The stored counts of each month, oldest first."""
    rows = _rows(
        conn,
        "SELECT month, markets_reporting, fallback_count, missing_lag_count, not_scored_count,"
        f" least({MAX_ALERTS}, markets_reporting) AS k,"
        " fallback_count::double precision / markets_reporting AS fallback_rate"
        " FROM data_health ORDER BY month",
    )
    return [DataHealthMonth(**row) for row in rows]


def read_model_versions(conn: psycopg.Connection) -> list[ModelVersion]:
    """All versions, newest first, each with its newest whole matured_12m window."""
    metrics: dict[str, list[MetricValue]] = {}
    for row in _rows(
        conn,
        "SELECT model_version_id, window_label, metric, value FROM ("
        "  SELECT *, max(window_label) OVER (PARTITION BY model_version_id) AS newest"
        "  FROM evaluation_results"
        "  WHERE window_label ~ '^matured_12m_to_[0-9]{4}-[0-9]{2}$') AS whole"
        " WHERE window_label = newest ORDER BY model_version_id, metric",
    ):
        metrics.setdefault(row.pop("model_version_id"), []).append(MetricValue(**row))
    versions = _rows(
        conn,
        "SELECT model_version_id, created_at, model, status, training_window, git_sha"
        " FROM model_versions ORDER BY created_at DESC, model_version_id DESC",
    )
    return [
        ModelVersion(**version, metrics=metrics.get(version["model_version_id"], []))
        for version in versions
    ]


def read_pipeline_runs(conn: psycopg.Connection, limit: int) -> list[PipelineRun]:
    """The newest runs, newest first."""
    rows = _rows(
        conn,
        "SELECT pipeline_run_id, month, step, trigger, status, started_at, finished_at, error"
        " FROM pipeline_runs ORDER BY pipeline_run_id DESC LIMIT %s",
        (limit,),
    )
    return [PipelineRun(**row) for row in rows]
