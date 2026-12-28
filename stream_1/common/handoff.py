"""Checks a Parquet handoff file against contract 4."""

from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

INT, FLOAT, TEXT = "int64", "float64", "string"

COLUMNS: dict[str, dict[str, str]] = {
    "prices": {"market_id": INT, "month": TEXT, "price_kes_per_kg": FLOAT},
    "markets": {"market_id": INT, "name": TEXT, "latitude": FLOAT, "longitude": FLOAT},
    "features": {
        "market_id": INT,
        "month": TEXT,
        "chg_1m": FLOAT,
        "chg_3m": FLOAT,
        "chg_6m": FLOAT,
        "month_of_year": INT,
        "latitude": FLOAT,
        "longitude": FLOAT,
        "miss_chg_1m": INT,
        "miss_chg_3m": INT,
        "miss_chg_6m": INT,
        "label": FLOAT,
    },
    "predictions": {
        "model_version_id": TEXT,
        "market_id": INT,
        "month": TEXT,
        "score": FLOAT,
        "rank": INT,
        "source": TEXT,
    },
    "evaluation_results": {
        "model_version_id": TEXT,
        "window_label": TEXT,
        "metric": TEXT,
        "value": FLOAT,
    },
}
KEYS = {
    "prices": ["market_id", "month"],
    "markets": ["market_id"],
    "features": ["market_id", "month"],
    "predictions": ["model_version_id", "market_id", "month"],
    "evaluation_results": ["model_version_id", "window_label", "metric"],
}
NULLS_ALLOWED = {
    "features": {"chg_1m", "chg_3m", "chg_6m", "label"},
    "evaluation_results": {"value"},
}
MONTH_PATTERN = r"[0-9]{4}-(?:0[1-9]|1[0-2])"


def validate_handoff(kind: str, path: str | Path) -> list[str]:
    """Return every broken rule as one line of text. An empty list means the file is good."""
    try:
        with pq.ParquetFile(path) as file:
            table = file.read()
    except pa.ArrowInvalid as error:
        return [f"not a readable Parquet file: {error}"]
    # The value checks need the right columns and types, so they run only after these pass
    return _structure_problems(kind, table) or _value_problems(kind, table.to_pandas())


def _structure_problems(kind: str, table: pa.Table) -> list[str]:
    expected = COLUMNS[kind]
    if table.column_names != list(expected):
        return [f"columns are {', '.join(table.column_names)}; expected {', '.join(expected)}"]
    found = {field.name: _type_name(field.type) for field in table.schema}
    return [
        f"{column} is {found[column]}; expected {wanted}"
        for column, wanted in expected.items()
        if found[column] != wanted
    ]


def _type_name(data_type: pa.DataType) -> str:
    """The contract's name for an Arrow type."""
    if pa.types.is_float64(data_type):
        return FLOAT  # Arrow calls it double
    if pa.types.is_large_string(data_type):
        return TEXT
    return str(data_type)


def _value_problems(kind: str, rows: pd.DataFrame) -> list[str]:
    problems: list[str] = []

    def check(good: pd.Series, message: str) -> None:
        bad = int((~good).sum())
        if bad:
            problems.append(f"{message} ({bad} rows)")

    for column in rows.columns:
        if column not in NULLS_ALLOWED.get(kind, set()):
            check(rows[column].notna(), f"{column} must not be null")
    check(~rows.duplicated(KEYS[kind]), f"duplicate key: {', '.join(KEYS[kind])}")
    if "month" in rows:
        month_ok = rows["month"].astype("string").str.fullmatch(MONTH_PATTERN).fillna(False)
        check(month_ok.astype(bool), "month must match YYYY-MM")
    if kind == "features":
        check(rows["month_of_year"].between(1, 12), "month_of_year must be 1 to 12")
        month_number = pd.to_numeric(rows["month"].astype("string").str[5:], errors="coerce")
        check(
            (rows["month_of_year"] == month_number).fillna(False).astype(bool),
            "month_of_year must equal the month",
        )
        for lag in ("chg_1m", "chg_3m", "chg_6m"):
            check(rows[f"miss_{lag}"] == rows[lag].isna(), f"miss_{lag} must agree with {lag}")
        check(rows["label"].isna() | rows["label"].isin([0, 1]), "label must be 0, 1 or null")
    if kind == "predictions":
        check(rows["score"].between(0, 1), "score must be between 0 and 1")
        check(rows["source"].isin(["model", "rule"]), "source must be model or rule")
    if kind == "evaluation_results":
        check(
            rows["model_version_id"].isin(["rule-v1", "xgboost"]),
            "model_version_id must be rule-v1 or xgboost",
        )
    return problems
