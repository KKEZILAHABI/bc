"""Reads the stored prices and markets as the tables of contract 4."""

import hashlib

import pandas as pd
import psycopg

PRICE_TYPES = {"market_id": "int64", "month": "object", "price_kes_per_kg": "float64"}
MARKET_TYPES = {"market_id": "int64", "name": "object", "latitude": "float64"}
MARKET_TYPES["longitude"] = "float64"


def read_prices(conn: psycopg.Connection, up_to: str) -> pd.DataFrame:
    """Every stored price up to and including a month. Later prices are never read."""
    rows = conn.execute(
        "SELECT market_id, month, price_kes_per_kg FROM prices_monthly"
        " WHERE month <= %s ORDER BY market_id, month",
        (up_to,),
    ).fetchall()
    return pd.DataFrame(rows, columns=list(PRICE_TYPES)).astype(PRICE_TYPES)


def read_markets(conn: psycopg.Connection) -> pd.DataFrame:
    """Every stored market."""
    rows = conn.execute(
        "SELECT market_id, name, latitude, longitude FROM markets ORDER BY market_id"
    ).fetchall()
    return pd.DataFrame(rows, columns=list(MARKET_TYPES)).astype(MARKET_TYPES)


def month_is_stored(conn: psycopg.Connection, month: str) -> bool:
    """True if at least one market has a price in the month."""
    row = conn.execute("SELECT 1 FROM prices_monthly WHERE month = %s LIMIT 1", (month,))
    return row.fetchone() is not None


def prices_checksum(prices: pd.DataFrame) -> str:
    """SHA-256 of the prices, in the order read_prices returns them."""
    lines = (
        f"{row.market_id},{row.month},{row.price_kes_per_kg!r}\n"
        for row in prices.itertuples(index=False)
    )
    return hashlib.sha256("".join(lines).encode()).hexdigest()
