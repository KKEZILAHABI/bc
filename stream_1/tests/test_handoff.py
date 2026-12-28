"""The handoff validator, the validate-handoff command, and the committed samples."""

from pathlib import Path
from typing import Any

import pandas as pd
import pytest

from stream_1.common.handoff import COLUMNS, validate_handoff
from stream_1.pipeline.__main__ import HANDOFF_KINDS, main
from stream_1.pipeline.export_samples import SAMPLES_DIR, export_samples

GOOD = {
    "prices": pd.DataFrame(
        {"market_id": [1, 1], "month": ["2024-01", "2024-02"], "price_kes_per_kg": [40.0, 41.0]}
    ),
    "markets": pd.DataFrame(
        {"market_id": [1, 2], "name": ["A", "B"], "latitude": [-1.0, -2.0], "longitude": [36.0, 37]}
    ),
    "features": pd.DataFrame(
        {
            "market_id": [1, 1],
            "month": ["2024-01", "2024-02"],
            "chg_1m": [None, 0.1],
            "chg_3m": [0.2, 0.2],
            "chg_6m": [0.3, 0.3],
            "month_of_year": [1, 2],
            "latitude": [-1.0, -1.0],
            "longitude": [36.0, 36.0],
            "miss_chg_1m": [1, 0],
            "miss_chg_3m": [0, 0],
            "miss_chg_6m": [0, 0],
            "label": [1.0, None],
        }
    ),
    "predictions": pd.DataFrame(
        {
            "model_version_id": "rule-v1",
            "market_id": [1, 2],
            "month": "2024-01",
            "score": [1.0, 0.0],
            "rank": [1, 2],
            "source": ["model", "rule"],
        }
    ),
    "evaluation_results": pd.DataFrame(
        {
            "model_version_id": ["rule-v1", "xgboost"],
            "window_label": "wf_2024-07_2024-12",
            "metric": "brier",
            "value": [None, 0.2],
        }
    ),
}


def _write(path: Path, table: pd.DataFrame) -> Path:
    table.to_parquet(path, index=False)
    return path


@pytest.mark.parametrize("kind", COLUMNS)
def test_good_files_pass(tmp_path: Path, kind: str) -> None:
    assert validate_handoff(kind, _write(tmp_path / "f.parquet", GOOD[kind])) == []


@pytest.mark.parametrize(
    ("kind", "column", "values", "problem"),
    [
        ("prices", "month", ["2024-01", "2024-01"], "duplicate key: market_id, month"),
        ("markets", "market_id", [1, 1], "duplicate key: market_id"),
        ("features", "market_id", None, "duplicate key"),
        ("predictions", "market_id", [1, 1], "duplicate key: model_version_id, market_id, month"),
        ("evaluation_results", "model_version_id", ["xgboost"] * 2, "duplicate key"),
        ("prices", "month", ["2024-01", "2024-13"], "month must match YYYY-MM"),
        ("prices", "month", ["2024-01", "2024-02-01"], "month must match YYYY-MM"),
        ("prices", "month", ["2024-01", None], "month must not be null"),
        ("prices", "price_kes_per_kg", [40.0, None], "price_kes_per_kg must not be null"),
        ("features", "month_of_year", [1, 13], "month_of_year must be 1 to 12"),
        ("features", "month_of_year", [1, 3], "month_of_year must equal the month"),
        ("features", "miss_chg_1m", [0, 0], "miss_chg_1m must agree with chg_1m"),
        ("features", "miss_chg_3m", [0, 1], "miss_chg_3m must agree with chg_3m"),
        ("features", "miss_chg_6m", [2, 0], "miss_chg_6m must agree with chg_6m"),
        ("features", "label", [0.5, None], "label must be 0, 1 or null"),
        ("predictions", "score", [1.01, 0.0], "score must be between 0 and 1"),
        ("predictions", "score", [1.0, -0.01], "score must be between 0 and 1"),
        ("predictions", "source", ["model", "guess"], "source must be model or rule"),
        ("evaluation_results", "model_version_id", ["rule-v1", "xgb-1"], "must be rule-v1 or"),
        ("prices", "market_id", [1.0, 2.0], "market_id is float64; expected int64"),
        ("prices", "market_id", ["1", "2"], "market_id is string; expected int64"),
        ("features", "label", [1, 0], "label is int64; expected float64"),
    ],
)
def test_each_broken_rule_fails(
    tmp_path: Path, kind: str, column: str, values: list[Any] | None, problem: str
) -> None:
    table = GOOD[kind]
    if values is None:
        table = pd.concat([table, table.iloc[[0]]], ignore_index=True)
    else:
        table = table.assign(**{column: values})
    problems = validate_handoff(kind, _write(tmp_path / "f.parquet", table))
    assert any(problem in line for line in problems), problems


def test_wrong_columns_order_or_format_fail(tmp_path: Path) -> None:
    path = tmp_path / "f.parquet"
    good = GOOD["prices"]
    for table in (good[good.columns[::-1]], good.assign(extra=1), good.drop(columns="month")):
        assert (
            "expected market_id, month, price_kes_per_kg"
            in validate_handoff("prices", _write(path, table))[0]
        )
    path.write_text("market_id,month\n")
    assert "not a readable Parquet file" in validate_handoff("prices", path)[0]


def test_command(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert HANDOFF_KINDS == tuple(COLUMNS)
    path = str(_write(tmp_path / "f.parquet", GOOD["prices"]))
    main(["validate-handoff", "--kind", "prices", "--path", path])
    assert "valid prices file" in capsys.readouterr().out
    with pytest.raises(SystemExit) as stopped:
        main(["validate-handoff", "--kind", "markets", "--path", path])
    assert stopped.value.code == 1
    assert "expected market_id, name" in capsys.readouterr().out


def test_committed_samples_match_the_pinned_file(tmp_path: Path) -> None:
    export_samples(tmp_path)
    for kind, rows in (("prices", 1257), ("markets", 20), ("features", 1257)):
        committed = SAMPLES_DIR / f"{kind}.parquet"
        assert validate_handoff(kind, committed) == []
        table = pd.read_parquet(committed)
        assert len(table) == rows
        pd.testing.assert_frame_equal(table, pd.read_parquet(tmp_path / f"{kind}.parquet"))
