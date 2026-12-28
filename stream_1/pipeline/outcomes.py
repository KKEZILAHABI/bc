"""The outcomes command: judge every market-month whose three months have passed."""

import psycopg

from stream_1.adapters import stream2
from stream_1.common.db import connect
from stream_1.common.months import shift_month
from stream_1.pipeline.runs import record_run
from stream_1.pipeline.stored import month_is_stored, read_prices

# A label looks at the three months after its own month
LABEL_MONTHS = 3


def outcomes(month: str, *, trigger: str = "manual", url: str | None = None) -> str:
    """Store the outcomes that can be judged in a month. Returns the status of the step."""
    with record_run(month, "outcomes", trigger, url) as run:
        with connect(url) as conn:
            if month_is_stored(conn, month):
                new, filled = _write(conn, month)
                status, detail = "success", f"{new} new, {filled} nulls filled"
            else:
                status, detail = "skipped", "no prices for this month"
        run.status = status
    print(f"outcomes {month}: {status} ({detail})")
    return status


def _write(conn: psycopg.Connection, month: str) -> tuple[int, int]:
    """Insert missing outcomes and fill nulls. A 0 or 1 is never changed."""
    known = dict(
        ((market_id, judged), has_outcome)
        for market_id, judged, has_outcome in conn.execute(
            "SELECT p.market_id, p.month, o.market_id IS NOT NULL"
            " FROM prices_monthly p LEFT JOIN outcomes o USING (market_id, month)"
            " WHERE p.month <= %s AND o.label IS NULL",
            (shift_month(month, -LABEL_MONTHS),),
        )
    )
    new_rows, filled_rows = [], []
    for row in stream2().label_market_months(read_prices(conn, month)).itertuples(index=False):
        has_outcome = known.get((row.market_id, row.month))
        label = None if row.label != row.label else int(row.label)  # NaN is not equal to itself
        if has_outcome is False:
            new_rows.append((row.market_id, row.month, label))
        elif has_outcome and label is not None:
            filled_rows.append((label, row.market_id, row.month))
    with conn.cursor() as cursor:
        cursor.executemany(
            "INSERT INTO outcomes (market_id, month, label, resolved_at)"
            " VALUES (%s, %s, %s, now())",
            new_rows,
        )
        cursor.executemany(
            "UPDATE outcomes SET label = %s, resolved_at = now()"
            " WHERE market_id = %s AND month = %s AND label IS NULL",
            filled_rows,
        )
    return len(new_rows), len(filled_rows)
