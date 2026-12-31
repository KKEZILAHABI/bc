"""Column names of contracts 1 and 4, in contract order."""

KEY = ["market_id", "month"]
LAG_COLUMNS = ["chg_1m", "chg_3m", "chg_6m"]
MISS_COLUMNS = ["miss_chg_1m", "miss_chg_3m", "miss_chg_6m"]
MODEL_FEATURES = [*LAG_COLUMNS, "month_of_year", "latitude", "longitude", *MISS_COLUMNS]


def require_columns(table, columns: list[str], what: str) -> None:
    """Raise a clear error if `table` lacks any of `columns`."""
    missing = [column for column in columns if column not in table.columns]
    if missing:
        raise ValueError(f"{what} is missing columns: {missing}")
