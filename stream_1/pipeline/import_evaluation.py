"""The import-evaluation command: load metrics that were computed offline."""

from pathlib import Path

import pandas as pd
import psycopg

from stream_1.common.db import connect
from stream_1.common.handoff import validate_handoff
from stream_1.pipeline.evaluate import store_results
from stream_1.pipeline.versions import RULE_VERSION


class ImportEvaluationError(RuntimeError):
    """Nothing was loaded."""


def import_evaluation(path: Path, xgb_version: str | None, *, url: str | None = None) -> int:
    """Load a valid evaluation_results file, all of it or nothing. Returns the row count."""
    problems = validate_handoff("evaluation_results", path)
    if problems:
        raise ImportEvaluationError(f"{path} breaks contract 4: {'; '.join(problems)}")
    table = pd.read_parquet(path)
    with connect(url) as conn:
        if xgb_version is not None:
            _check_xgb_version(conn, xgb_version)
        elif (table["model_version_id"] != RULE_VERSION).any():
            raise ImportEvaluationError("the file has xgboost rows, so --xgb-version is needed")
        rows = [
            (
                RULE_VERSION if row.model_version_id == RULE_VERSION else str(xgb_version),
                row.window_label,
                row.metric,
                None if pd.isna(row.value) else row.value,
            )
            for row in table.itertuples(index=False)
        ]
        store_results(conn, rows)
    print(f"import-evaluation: {len(rows)} rows from {path}")
    return len(rows)


def _check_xgb_version(conn: psycopg.Connection, xgb_version: str) -> None:
    row = conn.execute(
        "SELECT 1 FROM model_versions WHERE model_version_id = %s AND model = 'xgboost'",
        (xgb_version,),
    )
    if row.fetchone() is None:
        raise ImportEvaluationError(f"not a registered xgboost version: {xgb_version}")
