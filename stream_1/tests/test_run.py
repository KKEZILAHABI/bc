"""run, backfill, bootstrap, the lock and the schedule."""

from collections.abc import Iterator
from datetime import datetime

import pytest

from stream_1.common.months import shift_month
from stream_1.pipeline import evaluate as evaluate_module
from stream_1.pipeline import ingest as ingest_module
from stream_1.pipeline import run
from stream_1.pipeline.__main__ import main
from stream_1.tests.pipeline_helpers import add_prices, query, runs, snapshot, varied_prices

STEPS = ["outcomes", "score", "evaluate"]


class FakeSource:
    """Stands in for the price file: the made-up prices, up to a month that can move."""

    def __init__(self, url: str) -> None:
        self.url = url
        self.last = "2025-10"

    def write(self, conn, data, up_to, *, limit_history):
        limit = min(up_to or self.last, self.last)
        stored = set(conn.execute("SELECT market_id, month FROM prices_monthly").fetchall())
        new = {
            market: {
                month: price
                for month, price in months.items()
                if month <= limit and (market, month) not in stored
            }
            for market, months in varied_prices().items()
        }
        count = sum(map(len, new.values()))
        add_prices(self.url, new)
        in_file = up_to is None or up_to <= self.last
        status = "success" if count and in_file else "skipped" if up_to and in_file else "waiting"
        return ingest_module.IngestResult(status, count, count, 0)


@pytest.fixture
def source(pipeline_url: str, monkeypatch: pytest.MonkeyPatch) -> Iterator[FakeSource]:
    fake = FakeSource(pipeline_url)
    monkeypatch.setattr(ingest_module, "_write", fake.write)
    yield fake


def _new_runs(url: str, count: int) -> list[tuple]:
    return runs(url)[count:]


def test_run_month(pipeline_url: str, source: FakeSource) -> None:
    main(["run", "--month", "2025-10"])
    assert runs(pipeline_url) == [
        ("2025-10", step, "manual", "success") for step in ["ingest", *STEPS]
    ]
    before = snapshot(pipeline_url)
    main(["run", "--month", "2025-10"])
    assert snapshot(pipeline_url) == before
    main(["run", "--month", "2025-11"])  # not published yet: exit code 0, no later steps
    assert runs(pipeline_url)[8:] == [("2025-11", "ingest", "manual", "waiting")]


def test_run_stops_at_the_first_failure(
    pipeline_url: str, source: FakeSource, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken():
        raise RuntimeError("broken")

    monkeypatch.setattr("stream_1.pipeline.score.stream2", broken)
    with pytest.raises(RuntimeError, match="broken"):
        run.run_month("2025-10")
    assert [r[1::2] for r in runs(pipeline_url)] == [
        ("ingest", "success"),
        ("outcomes", "success"),
        ("score", "failed"),
    ]


def test_schedule(pipeline_url: str, source: FakeSource, monkeypatch: pytest.MonkeyPatch) -> None:
    run.run_month("2025-10")
    before, count = snapshot(pipeline_url), len(runs(pipeline_url))

    # Nothing new
    main(["run", "--scheduled"])
    assert _new_runs(pipeline_url, count) == [("2025-11", "ingest", "scheduled", "waiting")]
    assert snapshot(pipeline_url) == before

    # Two new months, but the evaluate step of the second one fails
    source.last = "2025-12"
    count = len(runs(pipeline_url))
    real_results = evaluate_module._results

    def broken_results(conn, month):
        if month == "2025-12":
            raise RuntimeError("broken")
        return real_results(conn, month)

    with monkeypatch.context() as patch:
        patch.setattr(evaluate_module, "_results", broken_results)
        with pytest.raises(RuntimeError, match="broken"):
            run.run_scheduled()
    assert _new_runs(pipeline_url, count) == [
        ("2025-11", "ingest", "scheduled", "success"),
        *[("2025-11", step, "scheduled", "success") for step in STEPS],
        ("2025-12", "outcomes", "scheduled", "success"),
        ("2025-12", "score", "scheduled", "success"),
        ("2025-12", "evaluate", "scheduled", "failed"),
    ]

    # The next day the failed month is retried, and only that one
    count = len(runs(pipeline_url))
    assert run.run_scheduled() == ["2025-12"]
    assert _new_runs(pipeline_url, count) == [
        ("2026-01", "ingest", "scheduled", "waiting"),
        ("2025-12", "outcomes", "scheduled", "success"),
        ("2025-12", "score", "scheduled", "skipped"),
        ("2025-12", "evaluate", "scheduled", "success"),
    ]
    assert run.run_scheduled() == []


def test_scheduled_month_on_an_empty_database(pipeline_url: str, source: FakeSource) -> None:
    source.last = "2023-12"
    assert run.run_scheduled() == []
    now = datetime.now(ingest_module.TIMEZONE).strftime("%Y-%m")
    assert runs(pipeline_url) == [(now, "ingest", "scheduled", "waiting")]


def test_backfill_replays_stored_months_and_is_safe_to_repeat(pipeline_url: str) -> None:
    prices = varied_prices()
    for months in prices.values():
        months.pop("2025-05", None)  # a month without any price
    add_prices(pipeline_url, prices)
    main(["backfill", "--from", "2025-03", "--to", "2025-08"])
    months = [m for m in (shift_month("2025-03", i) for i in range(6)) if m != "2025-05"]
    assert runs(pipeline_url) == [(m, s, "backfill", "success") for m in months for s in STEPS]
    before = snapshot(pipeline_url)
    main(["backfill", "--from", "2025-03", "--to", "2025-08"])
    assert snapshot(pipeline_url) == before


def test_bootstrap_does_nothing_when_prices_are_stored(pipeline_url: str) -> None:
    add_prices(pipeline_url, varied_prices())
    before = snapshot(pipeline_url)
    assert run.bootstrap() is False
    assert snapshot(pipeline_url) == before
    assert runs(pipeline_url) == []


@pytest.mark.parametrize(
    "arguments",
    [
        ["run", "--month", "2025-10"],
        ["run", "--scheduled"],
        ["backfill", "--from", "2025-03", "--to", "2025-04"],
        ["bootstrap"],
    ],
)
def test_a_second_command_exits_with_a_clear_message(
    pipeline_url: str, arguments: list[str]
) -> None:
    with run.pipeline_lock(), pytest.raises(SystemExit) as stopped:
        main(arguments)
    assert "another run, backfill or bootstrap is in progress" in str(stopped.value.code)
    assert runs(pipeline_url) == []
    with run.pipeline_lock():  # released again
        assert query(pipeline_url, "SELECT 1") == [(1,)]


@pytest.mark.parametrize("arguments", [[], ["--month", "2025-10", "--scheduled"]])
def test_run_needs_a_month_or_scheduled(arguments: list[str]) -> None:
    with pytest.raises(SystemExit) as stopped:
        main(["run", *arguments])
    assert stopped.value.code == 2
