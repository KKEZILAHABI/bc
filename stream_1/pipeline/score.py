"""The score command: store the baseline set and the live set of one month."""

import numpy as np
import pandas as pd
import psycopg

from stream_1.adapters import stream2, stream3
from stream_1.common.db import connect
from stream_1.common.months import shift_month
from stream_1.common.settings import get_settings
from stream_1.pipeline.outcomes import LABEL_MONTHS
from stream_1.pipeline.runs import record_run
from stream_1.pipeline.stored import prices_checksum, read_markets, read_prices
from stream_1.pipeline.versions import RULE_VERSION, ActiveVersion, read_active

KEY = ["market_id", "month"]
MISS_FLAGS = ["miss_chg_1m", "miss_chg_3m", "miss_chg_6m"]

# Scored rows (market_id, month, score, source) and unscored rows (market_id, month, reason)
PredictionSet = tuple[pd.DataFrame, pd.DataFrame]


class ScoreError(RuntimeError):
    """The live set must not be made."""


def score(month: str, *, trigger: str = "manual", url: str | None = None) -> str:
    """Store the sets that do not exist yet. Returns the status of the step."""
    written: list[str] = []
    with record_run(month, "score", trigger, url) as run:
        with connect(url) as conn:
            prices = read_prices(conn, month)
            if (prices["month"] == month).any():
                run.data_checksum = prices_checksum(prices)
                written = _write_sets(conn, prices, month, run.pipeline_run_id)
        run.status = "success" if written else "skipped"
    print(f"score {month}: {run.status} (sets written: {', '.join(written) or 'none'})")
    return run.status


def _write_sets(
    conn: psycopg.Connection, prices: pd.DataFrame, month: str, pipeline_run_id: int
) -> list[str]:
    """Write the baseline set, then the live set if it is allowed. Returns the versions."""
    features = stream2().build_features(prices, read_markets(conn))
    features = features[features["month"] == month].reset_index(drop=True)
    written = []
    if not _set_exists(conn, RULE_VERSION, month):
        _store(conn, RULE_VERSION, pipeline_run_id, features, _baseline_set(features))
        written.append(RULE_VERSION)
    active = read_active(conn)
    if (
        active.model_version_id != RULE_VERSION
        and month >= shift_month(active.training_end, LABEL_MONTHS)
        and not _set_exists(conn, active.model_version_id, month)
    ):
        live = _live_set(features, active)
        _store(conn, active.model_version_id, pipeline_run_id, features, live)
        written.append(active.model_version_id)
    return written


def _set_exists(conn: psycopg.Connection, model_version_id: str, month: str) -> bool:
    row = conn.execute(
        "SELECT EXISTS (SELECT 1 FROM predictions WHERE model_version_id = %(id)s"
        " AND month = %(month)s) OR EXISTS (SELECT 1 FROM unscored_markets"
        " WHERE model_version_id = %(id)s AND month = %(month)s)",
        {"id": model_version_id, "month": month},
    ).fetchone()
    return row == (True,)


def _baseline_set(features: pd.DataFrame) -> PredictionSet:
    """The rule for every market with chg_3m."""
    scored = stream2().rule_predict(features).assign(source="rule")
    missing = features[features["chg_3m"].isna()]
    no_history = missing[MISS_FLAGS].all(axis=1)
    reason = np.where(no_history, "no_price_history", "no_price_3_months_ago")
    return scored, missing[KEY].assign(reason=reason)


def _live_set(features: pd.DataFrame, active: ActiveVersion) -> PredictionSet:
    """The gate sends each market to the active model, to the rule, or to neither."""
    _check_implementation(active)
    gate = features[KEY].merge(stream3().apply_gate(features), on=KEY, how="left")
    parts = []
    to_model = features[gate["route"] == "model"]
    if len(to_model):
        predicted = stream3().model_predict(to_model, active.artifact_path)
        parts.append(predicted.assign(source="model"))
    to_rule = features[gate["route"] == "rule"]
    if len(to_rule) or not parts:
        parts.append(stream2().rule_predict(to_rule).assign(source="rule"))
    unscored = gate.loc[gate["route"] == "unscored", [*KEY, "reason"]]
    return pd.concat(parts, ignore_index=True), unscored


def _check_implementation(active: ActiveVersion) -> None:
    """A stub version needs the stub functions, and a real version the real ones."""
    implementation = get_settings().stream3_impl
    if (active.model == "stub") != (implementation == "stub"):
        raise ScoreError(
            f"the active version {active.model_version_id} has model {active.model},"
            f" but STREAM3_IMPL is {implementation}"
        )


def _store(
    conn: psycopg.Connection,
    model_version_id: str,
    pipeline_run_id: int,
    features: pd.DataFrame,
    prediction_set: PredictionSet,
) -> None:
    """Rank on the unclipped score, clip, and insert. Every reporting market must be there."""
    scored, unscored = prediction_set
    if sorted([*scored["market_id"], *unscored["market_id"]]) != sorted(features["market_id"]):
        raise ScoreError(f"{model_version_id}: the set does not hold each reporting market once")
    ranked = stream3().top_k_alerts(scored, len(features))
    ranked = ranked.assign(score=ranked["score"].clip(0, 1))
    with conn.cursor() as cursor:
        cursor.executemany(
            "INSERT INTO predictions"
            " (model_version_id, pipeline_run_id, market_id, month, score, rank, source)"
            " VALUES (%s, %s, %s, %s, %s, %s, %s)",
            [
                (model_version_id, pipeline_run_id, *row)
                for row in ranked[[*KEY, "score", "rank", "source"]].itertuples(
                    index=False, name=None
                )
            ],
        )
        cursor.executemany(
            "INSERT INTO unscored_markets"
            " (model_version_id, pipeline_run_id, market_id, month, reason)"
            " VALUES (%s, %s, %s, %s, %s)",
            [
                (model_version_id, pipeline_run_id, *row)
                for row in unscored[[*KEY, "reason"]].itertuples(index=False, name=None)
            ],
        )
