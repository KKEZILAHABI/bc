"""Constraints and seed data from contract 2. Each bad row differs from a good row in one value."""

from typing import Any

import psycopg
import pytest
from psycopg import sql
from psycopg.errors import CheckViolation, ForeignKeyViolation, UniqueViolation

MONTH = "2024-01"
BAD_MONTHS = ["2024-13", "2024-00", "2024-1", "24-01", "2024-01-01", "2024-01\n", ""]

GOOD_ROWS: dict[str, dict[str, Any]] = {
    "prices_monthly": {"market_id": 2, "month": MONTH, "price_kes_per_kg": 40.0},
    "pipeline_runs": {
        "month": MONTH,
        "step": "score",
        "trigger": "manual",
        "started_at": "2024-02-01T00:00:00Z",
        "status": "running",
    },
    "model_versions": {
        "model_version_id": "xgb-test",
        "model": "xgboost",
        "params_json": "{}",
        "training_window": "2006-01..2023-12",
        "status": "candidate",
    },
    "predictions": {
        "model_version_id": "rule-v1",
        "market_id": 2,
        "month": MONTH,
        "score": 0.5,
        "rank": 2,
        "source": "rule",
    },
    "unscored_markets": {
        "model_version_id": "rule-v1",
        "market_id": 2,
        "month": MONTH,
        "reason": "no_price_history",
    },
    "outcomes": {
        "market_id": 1,
        "month": MONTH,
        "label": None,
        "resolved_at": "2024-05-01T00:00:00Z",
    },
    "data_health": {
        "month": MONTH,
        "markets_reporting": 1,
        "fallback_count": 0,
        "missing_lag_count": 0,
        "not_scored_count": 0,
    },
}


def _insert(conn: psycopg.Connection, table: str, row: dict[str, Any]) -> None:
    query = sql.SQL("INSERT INTO {} ({}) VALUES ({})").format(
        sql.Identifier(table),
        sql.SQL(", ").join(map(sql.Identifier, row)),
        sql.SQL(", ").join(map(sql.Placeholder, row)),
    )
    conn.execute(query, row)


@pytest.fixture
def base(db: psycopg.Connection) -> psycopg.Connection:
    """Two markets, with a price, a score run and a rank 1 prediction for the first."""
    for market_id in (1, 2):
        _insert(
            db,
            "markets",
            {"market_id": market_id, "name": f"M{market_id}", "latitude": 0.0, "longitude": 36.0},
        )
    _insert(db, "prices_monthly", GOOD_ROWS["prices_monthly"] | {"market_id": 1})
    _insert(db, "pipeline_runs", GOOD_ROWS["pipeline_runs"])
    _insert(db, "predictions", _with_run(db, "predictions", {"market_id": 1, "rank": 1}))
    return db


def _with_run(conn: psycopg.Connection, table: str, changes: dict[str, Any]) -> dict[str, Any]:
    """The good row for a table with some values changed, linked to the score run if needed."""
    row = GOOD_ROWS[table] | changes
    if table in ("predictions", "unscored_markets") and "pipeline_run_id" not in row:
        run = conn.execute("SELECT max(pipeline_run_id) FROM pipeline_runs").fetchone()
        assert run is not None
        row["pipeline_run_id"] = run[0]
    return row


@pytest.mark.parametrize("table", GOOD_ROWS)
def test_good_row_is_accepted(base: psycopg.Connection, table: str) -> None:
    _insert(base, table, _with_run(base, table, {}))


@pytest.mark.parametrize("month", BAD_MONTHS)
@pytest.mark.parametrize("table", [name for name, row in GOOD_ROWS.items() if "month" in row])
def test_bad_month_format_is_rejected(base: psycopg.Connection, table: str, month: str) -> None:
    with pytest.raises(CheckViolation) as error:
        _insert(base, table, _with_run(base, table, {"month": month}))
    assert error.value.diag.constraint_name == f"{table}_month_format"


@pytest.mark.parametrize(
    ("table", "changes", "constraint"),
    [
        ("prices_monthly", {"price_kes_per_kg": 0}, "prices_monthly_price_positive"),
        ("pipeline_runs", {"step": "other"}, "pipeline_runs_step_known"),
        ("pipeline_runs", {"trigger": "other"}, "pipeline_runs_trigger_known"),
        ("pipeline_runs", {"status": "other"}, "pipeline_runs_status_known"),
        (
            "pipeline_runs",
            {"finished_at": "2024-02-01T00:01:00Z"},
            "pipeline_runs_running_not_finished",
        ),
        ("model_versions", {"model": "other"}, "model_versions_model_known"),
        ("model_versions", {"status": "other"}, "model_versions_status_known"),
        (
            "model_versions",
            {"training_window": "2006-01"},
            "model_versions_training_window_format",
        ),
        ("model_versions", {"model": "rule_3m"}, "model_versions_rule_has_no_window"),
        ("predictions", {"score": 1.01}, "predictions_score_range"),
        ("predictions", {"score": -0.01}, "predictions_score_range"),
        ("predictions", {"score": float("nan")}, "predictions_score_range"),
        ("predictions", {"rank": 0}, "predictions_rank_positive"),
        ("predictions", {"source": "other"}, "predictions_source_known"),
        ("unscored_markets", {"reason": "other"}, "unscored_markets_reason_known"),
        ("outcomes", {"label": 2}, "outcomes_label_known"),
    ],
)
def test_bad_value_is_rejected(
    base: psycopg.Connection, table: str, changes: dict[str, Any], constraint: str
) -> None:
    with pytest.raises(CheckViolation) as error:
        _insert(base, table, _with_run(base, table, changes))
    assert error.value.diag.constraint_name == constraint


@pytest.mark.parametrize(
    ("table", "changes", "constraint"),
    [
        ("model_versions", {"status": "active"}, "model_versions_one_active"),
        ("predictions", {"market_id": 1}, "predictions_pkey"),
        ("predictions", {"rank": 1}, "predictions_rank_unique"),
        ("prices_monthly", {"market_id": 1}, "prices_monthly_pkey"),
    ],
)
def test_duplicate_is_rejected(
    base: psycopg.Connection, table: str, changes: dict[str, Any], constraint: str
) -> None:
    with pytest.raises(UniqueViolation) as error:
        _insert(base, table, _with_run(base, table, changes))
    assert error.value.diag.constraint_name == constraint


@pytest.mark.parametrize(
    ("table", "changes"),
    [
        ("prices_monthly", {"market_id": 99}),
        ("predictions", {"market_id": 99}),
        ("predictions", {"model_version_id": "missing"}),
        ("predictions", {"pipeline_run_id": -1}),
        ("unscored_markets", {"market_id": 99}),
        ("unscored_markets", {"model_version_id": "missing"}),
        ("unscored_markets", {"pipeline_run_id": -1}),
        ("outcomes", {"market_id": 2}),
    ],
)
def test_unknown_reference_is_rejected(
    base: psycopg.Connection, table: str, changes: dict[str, Any]
) -> None:
    with pytest.raises(ForeignKeyViolation):
        _insert(base, table, _with_run(base, table, changes))


def test_rule_v1_exists_and_is_active(db: psycopg.Connection) -> None:
    rows = db.execute(
        "SELECT model_version_id, model, params_json, training_window, status FROM model_versions"
    ).fetchall()
    assert rows == [("rule-v1", "rule_3m", {}, None, "active")]
