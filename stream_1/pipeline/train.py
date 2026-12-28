"""The train command: train on rows up to month - 3 and register a candidate."""

from pathlib import Path

import pandas as pd
import psycopg

from stream_1.adapters import stream2, stream3
from stream_1.common.db import connect
from stream_1.common.months import shift_month
from stream_1.common.settings import get_settings
from stream_1.pipeline import versions
from stream_1.pipeline.outcomes import LABEL_MONTHS
from stream_1.pipeline.runs import Run, record_run
from stream_1.pipeline.stored import (
    month_is_stored,
    prices_checksum,
    read_markets,
    read_prices,
)


class TrainError(RuntimeError):
    """The training cannot be registered."""


def train(
    month: str,
    *,
    trigger: str = "manual",
    url: str | None = None,
    models_dir: Path | None = None,
    run: Run | None = None,
) -> str | None:
    """Train one version. Returns its ID, also if it existed; None if the month has no prices.

    run is a row that the caller has already logged as running, as the API does.
    """
    version_id = None
    with record_run(month, "train", trigger, url, run) as run:
        with connect(url) as conn:
            if month_is_stored(conn, month):
                prices = read_prices(conn, month)
                run.data_checksum = prices_checksum(prices)
                prefix = "stub" if get_settings().stream3_impl == "stub" else "xgb"
                version_id = versions.make_version_id(
                    prefix, month, run.data_checksum, get_settings().git_sha
                )
                if versions.version_exists(conn, version_id):
                    status, detail = "skipped", f"{version_id} already exists"
                else:
                    directory = models_dir or versions.MODELS_DIR
                    detail = _train(conn, prices, month, version_id, run.data_checksum, directory)
                    status = "success"
            else:
                status, detail = "skipped", "no prices for this month"
        run.status = status
    print(f"train {month}: {status} ({detail})")
    return version_id


def _train(
    conn: psycopg.Connection,
    prices: pd.DataFrame,
    month: str,
    version_id: str,
    data_checksum: str,
    models_dir: Path,
) -> str:
    """Train, save the artifact and register the candidate. Returns a summary."""
    rows = training_rows(conn, prices, month)
    if rows.empty:
        raise TrainError(f"no labelled rows up to {shift_month(month, -LABEL_MONTHS)}")
    window = f"{rows['month'].min()}..{rows['month'].max()}"
    artifact_path = models_dir / f"{version_id}.json"
    result = stream3().train_model(rows, artifact_path)
    if (result["model"] == "stub") != version_id.startswith("stub-"):
        raise TrainError(f"train_model returned model {result['model']!r} for {version_id}")
    if not artifact_path.is_file():
        raise TrainError(f"train_model did not write {artifact_path}")
    versions.register_candidate(
        conn,
        version_id,
        model=result["model"],
        params=result["params"],
        training_window=window,
        data_checksum=data_checksum,
        git_sha=get_settings().git_sha,
        artifact_path=artifact_path,
    )
    return (
        f"candidate {version_id}, window {window}, rows {result['n_rows']},"
        f" positive {result['n_positive']}, best iteration {result['best_iteration']}"
    )


def training_rows(conn: psycopg.Connection, prices: pd.DataFrame, month: str) -> pd.DataFrame:
    """Features with label, for months up to month - 3 that have at least one future price."""
    functions = stream2()
    rows = functions.build_features(prices, read_markets(conn)).merge(
        functions.label_market_months(prices),
        on=["market_id", "month"],
        how="left",
        validate="one_to_one",
    )
    usable = (rows["month"] <= shift_month(month, -LABEL_MONTHS)) & rows["label"].notna()
    return rows[usable].reset_index(drop=True)
