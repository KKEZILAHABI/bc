"""When an outcome is judged, and that a judged one never changes."""

from stream_1.pipeline.outcomes import outcomes
from stream_1.tests.pipeline_helpers import add_prices, history, query, runs, snapshot

# Market 2 only makes sure that every month has a price
FILLER = {2: history(*[40.0] * 12)}


def _labels(url: str, market_id: int = 1) -> dict[str, int | None]:
    return dict(query(url, "SELECT month, label FROM outcomes WHERE market_id = %s", market_id))


def test_outcome_waits_three_months(pipeline_url: str) -> None:
    add_prices(pipeline_url, FILLER | {1: history(40, 41, 40, 50)})
    outcomes("2024-03")
    assert _labels(pipeline_url) == {}
    outcomes("2024-04")
    assert _labels(pipeline_url) == {"2024-01": 1}


def test_only_prices_up_to_the_month_are_used(pipeline_url: str) -> None:
    add_prices(pipeline_url, FILLER | {1: history(40, 41, 40, 41, 80)})
    outcomes("2024-04")
    assert _labels(pipeline_url) == {"2024-01": 0}


def test_null_without_later_price_then_filled_once(pipeline_url: str) -> None:
    add_prices(pipeline_url, FILLER | {1: history(40)})
    outcomes("2024-04")
    assert _labels(pipeline_url) == {"2024-01": None}
    before = snapshot(pipeline_url)
    outcomes("2024-05")
    assert _labels(pipeline_url) == {"2024-01": None}
    assert [r for r in snapshot(pipeline_url)["outcomes"] if r[0] == 1] == [
        r for r in before["outcomes"] if r[0] == 1
    ]
    # A late price fills the null
    add_prices(pipeline_url, {1: {"2024-03": 41}})
    outcomes("2024-05")
    assert _labels(pipeline_url) == {"2024-01": 0}
    # A second late price would make it a spike, but a 0 never changes
    add_prices(pipeline_url, {1: {"2024-02": 90}})
    outcomes("2024-06")
    assert _labels(pipeline_url)["2024-01"] == 0


def test_a_one_never_changes(pipeline_url: str) -> None:
    add_prices(pipeline_url, FILLER | {1: history(40, 60, 40, 40)})
    outcomes("2024-04")
    first = query(pipeline_url, "SELECT * FROM outcomes WHERE market_id = 1")
    assert first[0][2] == 1
    outcomes("2024-06")
    again = query(pipeline_url, "SELECT * FROM outcomes WHERE market_id = 1 AND month = '2024-01'")
    assert again == first


def test_month_without_prices_is_skipped(pipeline_url: str) -> None:
    add_prices(pipeline_url, {1: history(40, 41)})
    assert outcomes("2027-03") == "skipped"
    assert _labels(pipeline_url) == {}
    assert runs(pipeline_url) == [("2027-03", "outcomes", "manual", "skipped")]
