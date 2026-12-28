"""The ingest command: load new market-months from the pinned file or HDX."""

import logging
import math
from dataclasses import dataclass

import httpx
import pandas as pd
import psycopg

from stream_1.common.db import connect
from stream_1.common.months import shift_month
from stream_1.ingest.clean import CleanData, clean
from stream_1.ingest.sources import load_hdx, load_markets, load_pinned
from stream_1.pipeline.runs import record_run

logger = logging.getLogger(__name__)

# HDX rows older than this many months before the latest stored month are not inserted
HDX_WINDOW_MONTHS = 3


@dataclass(frozen=True)
class IngestResult:
    """What one ingest did."""

    status: str
    market_months_added: int
    months_added: int
    revisions_ignored: int


def ingest(
    month: str,
    source: str,
    *,
    trigger: str = "manual",
    url: str | None = None,
    transport: httpx.BaseTransport | None = None,
) -> IngestResult:
    """Load months up to the given month, and log the step in pipeline_runs."""
    with record_run(month, "ingest", trigger, url) as run:
        raw = load_pinned() if source == "pinned" else load_hdx(transport)
        run.data_checksum = raw.checksum
        data = clean(raw.table(), load_markets())
        with connect(url) as conn:
            result = _write(conn, data, month, limit_history=source == "hdx")
        run.status = result.status
    logger.info("ingest %s: revisions ignored: %d", month, result.revisions_ignored)
    _print_summary(month, source, data, result)
    return result


def _write(
    conn: psycopg.Connection, data: CleanData, month: str, *, limit_history: bool
) -> IngestResult:
    """Insert the market-months that are not stored yet. Stored prices are never changed."""
    prices = data.prices[data.prices["month"] <= month]
    stored = {
        (market_id, stored_month): price
        for market_id, stored_month, price in conn.execute(
            "SELECT market_id, month, price_kes_per_kg FROM prices_monthly"
        )
    }
    stored_months = {stored_month for _, stored_month in stored}
    oldest = ""
    if limit_history and stored_months:
        oldest = shift_month(max(stored_months), -HDX_WINDOW_MONTHS)

    revisions = 0
    new_rows = []
    for row in prices.itertuples(index=False):
        old_price = stored.get((row.market_id, row.month))
        if old_price is not None:
            revisions += not math.isclose(old_price, row.price_kes_per_kg, rel_tol=1e-9)
        elif row.month >= oldest:
            new_rows.append((row.market_id, row.month, row.price_kes_per_kg))
    _insert(conn, data.markets, new_rows)

    in_file = month in set(prices["month"])
    if in_file and not new_rows and month not in stored_months:
        logger.warning("ingest: %s is older than %s, outside the HDX window", month, oldest)
    return IngestResult(
        status=_status(in_file, month in stored_months, len(new_rows)),
        market_months_added=len(new_rows),
        months_added=len({new_month for _, new_month, _ in new_rows}),
        revisions_ignored=revisions,
    )


def _status(in_file: bool, already_stored: bool, added: int) -> str:
    """Waiting comes first: later steps must not run for a month that has no data."""
    if not in_file and not already_stored:
        return "waiting"
    return "success" if added else "skipped"


def _insert(
    conn: psycopg.Connection, markets: pd.DataFrame, rows: list[tuple[int, str, float]]
) -> None:
    """Insert the prices, and first the markets they need. Stored markets stay as they are."""
    needed = {market_id for market_id, _, _ in rows}
    with conn.cursor() as cursor:
        cursor.executemany(
            "INSERT INTO markets (market_id, name, latitude, longitude)"
            " VALUES (%s, %s, %s, %s) ON CONFLICT (market_id) DO NOTHING",
            [row for row in markets.itertuples(index=False, name=None) if row[0] in needed],
        )
        cursor.executemany(
            "INSERT INTO prices_monthly (market_id, month, price_kes_per_kg) VALUES (%s, %s, %s)",
            rows,
        )


def _print_summary(month: str, source: str, data: CleanData, result: IngestResult) -> None:
    print(f"ingest {month} from {source}: {result.status}")
    print(f"  rows kept: {data.rows_kept}")
    for reason, count in data.rows_dropped.items():
        print(f"  rows dropped, {reason}: {count}")
    print(f"  markets: {len(data.markets)}")
    print(f"  months added: {result.months_added} ({result.market_months_added} market-months)")
    print(f"  revisions ignored: {result.revisions_ignored}")
