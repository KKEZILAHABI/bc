"""The evaluate command: metrics of the matured windows, and the data health of the month."""

from collections.abc import Iterator

import pandas as pd
import psycopg

from stream_1.adapters import stream2, stream3
from stream_1.common.db import connect
from stream_1.common.months import shift_month
from stream_1.pipeline.outcomes import LABEL_MONTHS
from stream_1.pipeline.runs import record_run
from stream_1.pipeline.score import MISS_FLAGS
from stream_1.pipeline.stored import month_is_stored, read_markets, read_prices
from stream_1.pipeline.versions import RULE_VERSION

WINDOW_LENGTHS = (12, 6)
FEB_MAR = ("02", "03")
MAX_ALERTS = 5

Metrics = dict[str, float | None]
ResultRow = tuple[str, str, str, float | None]


def evaluate(month: str, *, trigger: str = "manual", url: str | None = None) -> str:
    """Evaluate every version in the windows ending at month - 3. Returns the status."""
    with record_run(month, "evaluate", trigger, url) as run:
        with connect(url) as conn:
            if month_is_stored(conn, month):
                results = _results(conn, month)
                store_results(conn, results)
                _store_data_health(conn, month)
                status, detail = "success", f"{len(results)} metrics"
            else:
                status, detail = "skipped", "no prices for this month"
        run.status = status
    print(f"evaluate {month}: {status} ({detail})")
    return status


def store_results(conn: psycopg.Connection, rows: list[ResultRow]) -> None:
    """Insert or update metric values; a value that did not change is left alone."""
    with conn.cursor() as cursor:
        cursor.executemany(
            "INSERT INTO evaluation_results (model_version_id, window_label, metric, value)"
            " VALUES (%s, %s, %s, %s) ON CONFLICT (model_version_id, window_label, metric)"
            " DO UPDATE SET value = EXCLUDED.value"
            " WHERE evaluation_results.value IS DISTINCT FROM EXCLUDED.value",
            rows,
        )


def windows(month: str) -> Iterator[tuple[str, list[str]]]:
    """Each window label with its calendar months, whole and split by season."""
    last = shift_month(month, -LABEL_MONTHS)
    for length in WINDOW_LENGTHS:
        label = f"matured_{length}m_to_{last}"
        months = [shift_month(last, -back) for back in reversed(range(length))]
        yield label, months
        yield f"{label}_febmar", [m for m in months if m[5:] in FEB_MAR]
        yield f"{label}_rest", [m for m in months if m[5:] not in FEB_MAR]


def _results(conn: psycopg.Connection, month: str) -> list[ResultRow]:
    last = shift_month(month, -LABEL_MONTHS)
    first = shift_month(last, 1 - max(WINDOW_LENGTHS))
    predictions = _read_predictions(conn, first, last)
    outcomes = _read_outcomes(conn, first, last)
    set_months = _read_set_months(conn, first, last)
    rows: list[ResultRow] = []
    for label, months in windows(month):
        in_window = predictions[predictions["month"].isin(months)]
        rule = in_window[in_window["model_version_id"] == RULE_VERSION]
        for version, own in in_window.groupby("model_version_id"):
            covered = set_months[str(version)] & set(months)
            judged = outcomes[outcomes["month"].isin(covered)]
            metrics = _version_metrics(str(version), own, rule, judged, label)
            rows += [(str(version), label, name, value) for name, value in metrics.items()]
    return rows


def _version_metrics(
    version: str, own: pd.DataFrame, rule: pd.DataFrame, outcomes: pd.DataFrame, label: str
) -> Metrics:
    """Metrics over the months in outcomes. Empty if no alert is judged.

    The caller leaves only the months the version has a set for. A month in which that set
    holds only unscored markets counts too: its spikes were missed.
    """
    metrics = _call_evaluate(own, outcomes, label)
    if not metrics["n_alerts"]:
        return {}
    if version == RULE_VERSION:
        # Contract 3: the rule score is not on a probability scale
        return metrics | {"brier": None}
    like_with_like = rule[rule["month"].isin(own["month"])]
    rule_metrics = _call_evaluate(like_with_like, outcomes, label)
    precision, rule_precision = metrics["precision_at_k"], rule_metrics["precision_at_k"]
    lift = None if precision is None or rule_precision is None else precision - rule_precision
    return metrics | {"lift_over_rule": lift}


def _call_evaluate(predictions: pd.DataFrame, outcomes: pd.DataFrame, label: str) -> Metrics:
    """The one evaluation function, used for the model and the rule alike."""
    columns = ["market_id", "month", "score", "rank", "k", "source"]
    table = stream2().evaluate(predictions[columns], outcomes, label)
    return {
        row.metric: None if pd.isna(row.value) else float(row.value)
        for row in table.itertuples(index=False)
    }


def _read_predictions(conn: psycopg.Connection, first: str, last: str) -> pd.DataFrame:
    """Stored predictions with K, which counts the unscored markets of the same set."""
    rows = conn.execute(
        "SELECT p.model_version_id, p.market_id, p.month, p.score, p.rank, p.source,"
        " least(%(cap)s, count(*) OVER (PARTITION BY p.model_version_id, p.month)"
        "  + (SELECT count(*) FROM unscored_markets u"
        "     WHERE u.model_version_id = p.model_version_id AND u.month = p.month))"
        " FROM predictions p WHERE p.month BETWEEN %(first)s AND %(last)s"
        " ORDER BY p.model_version_id, p.month, p.rank",
        {"cap": MAX_ALERTS, "first": first, "last": last},
    ).fetchall()
    names = ["model_version_id", "market_id", "month", "score", "rank", "source", "k"]
    return pd.DataFrame(rows, columns=names)


def _read_set_months(conn: psycopg.Connection, first: str, last: str) -> dict[str, set[str]]:
    """The months for which each version has a set, scored or not."""
    found: dict[str, set[str]] = {}
    for version, month in conn.execute(
        "SELECT model_version_id, month FROM predictions WHERE month BETWEEN %(a)s AND %(b)s"
        " UNION SELECT model_version_id, month FROM unscored_markets"
        " WHERE month BETWEEN %(a)s AND %(b)s",
        {"a": first, "b": last},
    ):
        found.setdefault(version, set()).add(month)
    return found


def _read_outcomes(conn: psycopg.Connection, first: str, last: str) -> pd.DataFrame:
    rows = conn.execute(
        "SELECT market_id, month, label FROM outcomes WHERE month BETWEEN %s AND %s"
        " ORDER BY month, market_id",
        (first, last),
    ).fetchall()
    return pd.DataFrame(rows, columns=["market_id", "month", "label"]).astype({"label": "float64"})


def _store_data_health(conn: psycopg.Connection, month: str) -> None:
    """Counts of the month, always from the gate and not from the active model."""
    features = stream2().build_features(read_prices(conn, month), read_markets(conn))
    features = features[features["month"] == month]
    routes = stream3().apply_gate(features)["route"]
    counts = (
        len(features),
        int((routes == "rule").sum()),
        int(features[MISS_FLAGS].any(axis=1).sum()),
        int((routes == "unscored").sum()),
    )
    conn.execute(
        "INSERT INTO data_health AS old (month, markets_reporting, fallback_count,"
        " missing_lag_count, not_scored_count) VALUES (%s, %s, %s, %s, %s)"
        " ON CONFLICT (month) DO UPDATE SET markets_reporting = EXCLUDED.markets_reporting,"
        " fallback_count = EXCLUDED.fallback_count,"
        " missing_lag_count = EXCLUDED.missing_lag_count,"
        " not_scored_count = EXCLUDED.not_scored_count"
        " WHERE (old.markets_reporting, old.fallback_count, old.missing_lag_count,"
        " old.not_scored_count) IS DISTINCT FROM (EXCLUDED.markets_reporting,"
        " EXCLUDED.fallback_count, EXCLUDED.missing_lag_count, EXCLUDED.not_scored_count)",
        (month, *counts),
    )
