"""Made-up price histories and database snapshots for the pipeline tests."""

from stream_1.common.db import connect
from stream_1.common.months import shift_month

START = "2024-01"
TABLES = {
    "markets": "market_id",
    "prices_monthly": "market_id, month",
    "model_versions": "model_version_id",
    "predictions": "model_version_id, month, rank",
    "unscored_markets": "model_version_id, month, market_id",
    "outcomes": "market_id, month",
    "evaluation_results": "model_version_id, window_label, metric",
    "data_health": "month",
}


def history(*prices: float | None, start: str = START) -> dict[str, float]:
    """Prices of consecutive months; None is a month without a price."""
    return {shift_month(start, i): p for i, p in enumerate(prices) if p is not None}


def add_prices(url: str, prices: dict[int, dict[str, float]]) -> None:
    """Store prices, and the markets they need."""
    with connect(url) as conn, conn.cursor() as cursor:
        cursor.executemany(
            "INSERT INTO markets VALUES (%s, %s, 0, 37) ON CONFLICT DO NOTHING",
            [(market_id, f"Market {market_id}") for market_id in prices],
        )
        cursor.executemany(
            "INSERT INTO prices_monthly (market_id, month, price_kes_per_kg) VALUES (%s, %s, %s)",
            [(m, month, price) for m, months in prices.items() for month, price in months.items()],
        )


def add_version(url: str, name: str, model: str, window: str) -> None:
    """Register a candidate without training it."""
    with connect(url) as conn:
        conn.execute(
            "INSERT INTO model_versions (model_version_id, model, params_json, training_window,"
            " artifact_path, status) VALUES (%s, %s, '{}', %s, '/none.json', 'candidate')",
            (name, model, window),
        )


def query(url: str, sql: str, *parameters: object) -> list[tuple]:
    with connect(url) as conn:
        return conn.execute(sql, parameters).fetchall()


def snapshot(url: str, *without: str) -> dict[str, list[tuple]]:
    """Every row of every table except pipeline_runs."""
    return {
        table: query(url, f"SELECT * FROM {table} ORDER BY {key}")
        for table, key in TABLES.items()
        if table not in without
    }


def runs(url: str) -> list[tuple]:
    """month, step, trigger and status of every logged step."""
    return query(
        url, "SELECT month, step, trigger, status FROM pipeline_runs ORDER BY pipeline_run_id"
    )


def varied_prices(months: int = 24) -> dict[int, dict[str, float]]:
    """Seven markets that move differently; one starts late and one has gaps."""
    prices = {
        market: history(*[40 + (i * (market + 2) + market * market) % 23 for i in range(months)])
        for market in range(1, 6)
    }
    prices[6] = history(*[30.0 + i % 5 for i in range(4)], start=shift_month(START, months - 4))
    prices[7] = history(*[50.0 + i % 7 if i % 5 != 2 else None for i in range(months)])
    return prices
