"""The pipeline_runs log: one row per step."""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass

from stream_1.common.db import connect


@dataclass
class Run:
    """The log row of the step in progress. The step sets status and data_checksum."""

    pipeline_run_id: int
    status: str | None = None
    data_checksum: str | None = None


@contextmanager
def record_run(month: str, step: str, trigger: str, url: str | None = None) -> Iterator[Run]:
    """Log a step as running, then with its final status; an error is logged and raised again.

    The row has its own transactions, so it survives when the step's transaction rolls back.
    """
    with connect(url) as conn:
        row = conn.execute(
            "INSERT INTO pipeline_runs (month, step, trigger, started_at, status)"
            " VALUES (%s, %s, %s, now(), 'running') RETURNING pipeline_run_id",
            (month, step, trigger),
        ).fetchone()
    assert row is not None
    run = Run(row[0])
    try:
        yield run
        if run.status is None:
            raise RuntimeError(f"step {step} ended without a status")
    except Exception as error:
        run.status = "failed"
        _finish(run, f"{type(error).__name__}: {error}", url)
        raise
    _finish(run, None, url)


def _finish(run: Run, error: str | None, url: str | None) -> None:
    with connect(url) as conn:
        conn.execute(
            "UPDATE pipeline_runs SET status = %s, error = %s, data_checksum = %s,"
            " finished_at = now() WHERE pipeline_run_id = %s",
            (run.status, error, run.data_checksum, run.pipeline_run_id),
        )
