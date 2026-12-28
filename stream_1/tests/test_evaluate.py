"""Windows, metrics, lift and data health."""

from types import SimpleNamespace

import pytest

from stream_1.pipeline.evaluate import evaluate, windows
from stream_1.pipeline.outcomes import outcomes
from stream_1.pipeline.promote import promote
from stream_1.pipeline.score import score
from stream_1.stubs import stream2_stub
from stream_1.tests.pipeline_helpers import (
    add_prices,
    add_version,
    history,
    query,
    snapshot,
    varied_prices,
)


def _replay(url: str, first: str = "2024-01", last: str = "2025-12") -> None:
    months = query(
        url,
        "SELECT DISTINCT month FROM prices_monthly WHERE month BETWEEN %s AND %s ORDER BY 1",
        first,
        last,
    )
    for (month,) in months:
        outcomes(month)
        score(month)


def _metrics(url: str, version: str, label: str) -> dict[str, float | None]:
    return dict(
        query(
            url,
            "SELECT metric, value FROM evaluation_results"
            " WHERE model_version_id = %s AND window_label = %s",
            version,
            label,
        )
    )


def test_windows() -> None:
    found = dict(windows("2026-09"))
    assert list(found) == [
        f"matured_{n}m_to_2026-06{suffix}" for n in (12, 6) for suffix in ("", "_febmar", "_rest")
    ]
    assert found["matured_12m_to_2026-06"][0] == "2025-07"
    assert found["matured_6m_to_2026-06"] == [f"2026-0{n}" for n in range(1, 7)]
    assert found["matured_12m_to_2026-06_febmar"] == ["2026-02", "2026-03"]
    assert len(found["matured_12m_to_2026-06_rest"]) == 10


def test_model_covers_only_its_own_months(pipeline_url: str) -> None:
    add_prices(pipeline_url, varied_prices())
    add_version(pipeline_url, "stub-x", "stub", "2024-01..2025-03")
    promote("stub-x")
    _replay(pipeline_url)
    assert evaluate("2025-12") == "success"
    label = "matured_12m_to_2025-09"
    model = _metrics(pipeline_url, "stub-x", label)
    rule = _metrics(pipeline_url, "rule-v1", label)
    # The live set starts in 2025-06, so it covers 4 of the 12 months
    assert (model["n_months"], rule["n_months"]) == (4, 12)
    assert model["n_positive"] < rule["n_positive"]
    assert "lift_over_rule" not in rule

    # The rule's precision over the same 4 months, counted by hand in SQL
    (precision,) = query(
        pipeline_url,
        "SELECT avg(o.label)::float8 FROM predictions p JOIN outcomes o USING (market_id, month)"
        " WHERE p.model_version_id = 'rule-v1' AND p.month BETWEEN '2025-06' AND '2025-09'"
        " AND p.rank <= 5",
    )[0]
    assert model["lift_over_rule"] == pytest.approx(model["precision_at_k"] - precision)


def test_spikes_count_as_missed_in_a_month_with_only_unscored_markets(pipeline_url: str) -> None:
    # No price in 2024-04, so nothing has chg_3m in 2024-07, and that month has a spike
    prices = history(40, 40, 40, None, 40, 40, 40, 80, 80, 80, 80, 80)
    add_prices(pipeline_url, {1: prices, 2: prices})
    _replay(pipeline_url)
    assert query(pipeline_url, "SELECT 1 FROM predictions WHERE month = '2024-07'") == []
    evaluate("2024-10")
    metrics = _metrics(pipeline_url, "rule-v1", "matured_6m_to_2024-07")
    # Sets exist for 02, 03, 05, 06 and 07; the spikes are in 05, 06 and 07, two markets each
    assert (metrics["n_months"], metrics["n_positive"]) == (5, 6)
    assert metrics["recall_at_k"] == pytest.approx(4 / 6)


def test_model_and_rule_use_the_same_function(
    pipeline_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    add_prices(pipeline_url, varied_prices())
    add_version(pipeline_url, "stub-x", "stub", "2024-01..2025-03")
    promote("stub-x")
    _replay(pipeline_url)
    seen: list[set[str]] = []

    def spy(predictions, outcomes, window_label):
        seen.append(set(predictions["source"]))
        table = stream2_stub.evaluate(predictions, outcomes, window_label)
        return table.assign(value=table["value"].mask(table["metric"] == "precision_at_k", 0.125))

    real = SimpleNamespace(**{**vars(stream2_stub), "evaluate": spy})
    monkeypatch.setattr("stream_1.pipeline.evaluate.stream2", lambda: real)
    evaluate("2025-12")
    assert {"rule"} in seen and any("model" in sources for sources in seen)
    stored = query(
        pipeline_url,
        "SELECT model_version_id, value FROM evaluation_results WHERE metric = 'precision_at_k'",
    )
    assert {version for version, _ in stored} == {"rule-v1", "stub-x"}
    assert {value for _, value in stored} == {0.125}


def test_window_without_judged_alerts_is_skipped(pipeline_url: str) -> None:
    add_prices(pipeline_url, varied_prices())
    outcomes("2024-04")
    score("2024-04")
    evaluate("2024-04")  # the window ends in 2024-01, which has no predictions
    assert snapshot(pipeline_url)["evaluation_results"] == []
    assert len(snapshot(pipeline_url)["data_health"]) == 1


def test_data_health_comes_from_the_gate(pipeline_url: str) -> None:
    add_prices(pipeline_url, varied_prices())
    evaluate("2025-09")
    month, reporting, fallback, missing, unscored = snapshot(pipeline_url)["data_health"][0]
    assert (month, reporting) == ("2025-09", 7)
    assert unscored == 1
    assert fallback <= missing and missing >= 1


def test_month_without_prices_is_skipped(pipeline_url: str) -> None:
    add_prices(pipeline_url, varied_prices(6))
    assert evaluate("2026-01") == "skipped"
    assert snapshot(pipeline_url)["data_health"] == []
