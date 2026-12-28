"""The run, backfill and bootstrap commands, which chain the monthly steps."""

from collections.abc import Iterator
from contextlib import contextmanager

import httpx

from stream_1.common.db import connect
from stream_1.common.settings import get_settings
from stream_1.pipeline.evaluate import evaluate
from stream_1.pipeline.ingest import ingest, ingest_everything_new
from stream_1.pipeline.outcomes import outcomes
from stream_1.pipeline.score import score

# Any fixed number works, as long as it differs from the one of the migration runner
ADVISORY_LOCK_ID = 3407002
BOOTSTRAP_FROM, BOOTSTRAP_TO = "2021-01", "2026-09"


class PipelineBusyError(RuntimeError):
    """Another run, backfill or bootstrap holds the lock."""


@contextmanager
def pipeline_lock(url: str | None = None) -> Iterator[None]:
    """Hold the pipeline lock, or stop at once if another command holds it."""
    # Autocommit: the lock belongs to the session, and no transaction stays open meanwhile
    with connect(url, autocommit=True) as conn:
        row = conn.execute("SELECT pg_try_advisory_lock(%s)", (ADVISORY_LOCK_ID,)).fetchone()
        if row != (True,):
            raise PipelineBusyError(
                "another run, backfill or bootstrap is in progress; try again when it has finished"
            )
        yield


def run_month(
    month: str,
    *,
    trigger: str = "manual",
    url: str | None = None,
    transport: httpx.BaseTransport | None = None,
) -> str:
    """All four steps for one month. The first failure stops the run."""
    with pipeline_lock(url):
        source = get_settings().data_source
        result = ingest(month, source, trigger=trigger, url=url, transport=transport)
        if result.status == "waiting":
            print(f"run {month}: waiting, no prices for this month yet")
            return "waiting"
        _process(month, trigger, url)
    return "success"


def run_scheduled(
    *, url: str | None = None, transport: httpx.BaseTransport | None = None
) -> list[str]:
    """Ingest everything new, then process the months not evaluated yet, oldest first."""
    with pipeline_lock(url):
        source = get_settings().data_source
        ingest_everything_new(source, trigger="scheduled", url=url, transport=transport)
        months = _months_to_process(url)
        for month in months:
            _process(month, "scheduled", url)
    print(f"run --scheduled: {', '.join(months) or 'waiting, no new month'}")
    return months


def backfill(first: str, last: str, *, url: str | None = None) -> list[str]:
    """Replay every stored month of the range, oldest first."""
    with pipeline_lock(url):
        return _replay(first, last, url)


def bootstrap(*, url: str | None = None) -> bool:
    """Fill an empty database from the pinned file. Returns False if it already has prices."""
    with pipeline_lock(url):
        with connect(url) as conn:
            if conn.execute("SELECT 1 FROM prices_monthly LIMIT 1").fetchone() is not None:
                print("bootstrap: prices are already stored, nothing to do")
                return False
        ingest(BOOTSTRAP_TO, "pinned", trigger="backfill", url=url)
        _replay(BOOTSTRAP_FROM, BOOTSTRAP_TO, url)
    return True


def _process(month: str, trigger: str, url: str | None) -> None:
    outcomes(month, trigger=trigger, url=url)
    score(month, trigger=trigger, url=url)
    evaluate(month, trigger=trigger, url=url)


def _replay(first: str, last: str, url: str | None) -> list[str]:
    with connect(url) as conn:
        rows = conn.execute(
            "SELECT DISTINCT month FROM prices_monthly WHERE month BETWEEN %s AND %s"
            " ORDER BY month",
            (first, last),
        ).fetchall()
    months = [month for (month,) in rows]
    for month in months:
        _process(month, "backfill", url)
    print(f"backfill {first} to {last}: {len(months)} months")
    return months


def _months_to_process(url: str | None) -> list[str]:
    """Stored months later than the last month with a successful evaluate step."""
    with connect(url) as conn:
        rows = conn.execute(
            "SELECT DISTINCT month FROM prices_monthly WHERE month > coalesce("
            " (SELECT max(month) FROM pipeline_runs"
            "  WHERE step = 'evaluate' AND status = 'success'), '') ORDER BY month"
        ).fetchall()
    return [month for (month,) in rows]
