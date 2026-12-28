"""The baseline and live sets, the training guard, and no leakage."""

from pathlib import Path

import pytest

from stream_1.common.db import connect
from stream_1.common.settings import get_settings
from stream_1.pipeline.evaluate import evaluate
from stream_1.pipeline.outcomes import outcomes
from stream_1.pipeline.promote import promote
from stream_1.pipeline.score import ScoreError, score
from stream_1.pipeline.train import train
from stream_1.tests.pipeline_helpers import (
    add_prices,
    add_version,
    history,
    query,
    runs,
    snapshot,
    varied_prices,
)


def _sets(url: str, month: str) -> set[str]:
    return {v for (v,) in query(
        url, "SELECT DISTINCT model_version_id FROM predictions WHERE month = %s", month
    )}  # fmt: skip


def test_baseline_ranks_unclipped_and_gives_reasons(pipeline_url: str) -> None:
    # chg_3m in 2024-07: market 1 -10%, market 2 -5%, market 3 +150%, market 6 -5% (a tie)
    prices = {
        1: history(40, 40, 40, 100, 40, 40, 90),
        2: history(40, 40, 40, 100, 40, 40, 95),
        3: history(40, 40, 40, 40, 40, 40, 100),
        4: history(None, None, None, None, None, 40, 40),
        5: history(None, None, None, None, None, None, 40),
        6: history(40, 40, 40, 100, 40, 40, 95),
    }
    add_prices(pipeline_url, prices)
    assert score("2024-07") == "success"
    rows = query(
        pipeline_url,
        "SELECT model_version_id, market_id, score, rank, source FROM predictions ORDER BY rank",
    )
    assert rows == [
        ("rule-v1", 3, 1.0, 1, "rule"),
        ("rule-v1", 2, 0.0, 2, "rule"),
        ("rule-v1", 6, 0.0, 3, "rule"),
        ("rule-v1", 1, 0.0, 4, "rule"),
    ]
    unscored = "SELECT market_id, reason FROM unscored_markets ORDER BY market_id"
    assert query(pipeline_url, unscored) == [
        (4, "no_price_3_months_ago"),
        (5, "no_price_history"),
    ]


def test_live_set_uses_the_gate(pipeline_url: str) -> None:
    prices = {
        1: history(40, 40, 40, 40, 40, 40, 44),
        2: history(None, None, None, 40, None, None, 60),  # only chg_3m: the rule, +50%
        3: history(None, None, None, None, None, 40, 40),  # only chg_1m: unscored
        4: history(40, None, None, None, None, 40, 40),  # chg_3m missing only: the model
    }
    add_prices(pipeline_url, prices)
    add_version(pipeline_url, "stub-x", "stub", "2024-01..2024-04")
    promote("stub-x")
    score("2024-07")
    live = query(
        pipeline_url,
        "SELECT market_id, rank, source FROM predictions WHERE model_version_id = 'stub-x'"
        " ORDER BY rank",
    )
    assert live == [(2, 1, "rule"), (1, 2, "model"), (4, 3, "model")]
    reasons = "SELECT model_version_id, market_id, reason FROM unscored_markets ORDER BY 1, 2"
    assert query(pipeline_url, reasons) == [
        ("rule-v1", 3, "no_price_3_months_ago"),
        ("rule-v1", 4, "no_price_3_months_ago"),
        ("stub-x", 3, "no_price_3_months_ago"),
    ]


def test_training_guard(pipeline_url: str) -> None:
    add_prices(pipeline_url, varied_prices())
    add_version(pipeline_url, "stub-x", "stub", "2024-01..2024-10")
    promote("stub-x")
    score("2024-12")
    assert _sets(pipeline_url, "2024-12") == {"rule-v1"}
    score("2025-01")
    assert _sets(pipeline_url, "2025-01") == {"rule-v1", "stub-x"}


def test_live_set_is_added_beside_an_older_baseline(pipeline_url: str) -> None:
    add_prices(pipeline_url, varied_prices())
    score("2025-01")
    baseline = snapshot(pipeline_url)["predictions"]
    add_version(pipeline_url, "stub-x", "stub", "2024-01..2024-10")
    promote("stub-x")
    assert score("2025-01") == "success"
    after = snapshot(pipeline_url)["predictions"]
    assert [row for row in after if row[0] == "rule-v1"] == baseline
    assert _sets(pipeline_url, "2025-01") == {"rule-v1", "stub-x"}
    assert score("2025-01") == "skipped"


def test_month_without_prices_is_skipped(pipeline_url: str) -> None:
    add_prices(pipeline_url, varied_prices(12))
    assert score("2026-01") == "skipped"
    assert snapshot(pipeline_url)["predictions"] == []


@pytest.mark.parametrize(("model", "implementation"), [("stub", "real"), ("xgboost", "stub")])
def test_version_and_implementation_must_match(
    pipeline_url: str, monkeypatch: pytest.MonkeyPatch, model: str, implementation: str
) -> None:
    add_prices(pipeline_url, varied_prices())
    add_version(pipeline_url, "v", model, "2024-01..2024-10")
    promote("v")
    if implementation == "real":
        # Only the switch matters here: Stream 3 has not delivered its functions yet
        from stream_1.stubs import stream3_stub

        monkeypatch.setattr("stream_1.pipeline.score.stream3", lambda: stream3_stub)
        monkeypatch.setenv("STREAM3_IMPL", "real")
        get_settings.cache_clear()
    with pytest.raises(ScoreError, match=f"has model {model}, but STREAM3_IMPL is"):
        score("2025-06")
    assert snapshot(pipeline_url)["predictions"] == []  # one transaction: no baseline either
    assert runs(pipeline_url)[-1] == ("2025-06", "score", "manual", "failed")


def test_no_leakage(pipeline_url: str, tmp_path: Path) -> None:
    """Changing every price after M changes nothing stored for M."""
    month = "2025-10"  # market 6 is new, so it is unscored
    add_prices(pipeline_url, varied_prices())
    promote(str(train("2025-01", models_dir=tmp_path)))

    def stored() -> dict[str, list[tuple]]:
        with connect(pipeline_url) as conn:
            for table in ("predictions", "unscored_markets", "outcomes", "evaluation_results"):
                conn.execute(f"DELETE FROM {table}")
            conn.execute("DELETE FROM data_health")
        for replayed in ("2025-07", month):
            for step in (outcomes, score, evaluate):
                assert step(replayed) == "success"
        train("2025-01", models_dir=tmp_path)
        tables = snapshot(pipeline_url, "prices_monthly")
        # Not the run number or the clock, which differ between two runs
        tables["predictions"] = [(r[0], *r[2:]) for r in tables["predictions"]]
        tables["unscored_markets"] = [(r[0], *r[2:]) for r in tables["unscored_markets"]]
        tables["outcomes"] = [row[:3] for row in tables["outcomes"]]
        return tables

    before = stored()
    assert all(before.values())
    with connect(pipeline_url) as conn:
        changed = conn.execute(
            "UPDATE prices_monthly SET price_kes_per_kg = price_kes_per_kg * (1 + market_id)"
            " WHERE month > %s",
            (month,),
        ).rowcount
    assert changed > 0
    assert stored() == before
