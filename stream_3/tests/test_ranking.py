"""Top-K ranking against contract 1 and against the Stream 1 stub."""

import numpy as np
import pandas as pd
import pytest

from stream_1.stubs import stream3_stub
from stream_3.ranking import top_k_alerts


def _scored(scores: dict[int, float], source: str = "rule") -> pd.DataFrame:
    return pd.DataFrame(
        {"market_id": list(scores), "month": "2024-01", "score": scores.values(), "source": source}
    )


def _ranked(scores: dict[int, float], markets_reporting: int) -> pd.DataFrame:
    return top_k_alerts(_scored(scores), markets_reporting).set_index("market_id")


def test_ties_go_to_the_lowest_market_id() -> None:
    ranked = _ranked({30: 0.5, 10: 0.5, 20: 0.9}, 3)
    assert ranked["rank"].to_dict() == {20: 1, 10: 2, 30: 3}


def test_scores_stay_unclipped_and_negative_scores_keep_their_order() -> None:
    ranked = _ranked({1: -0.3, 2: -0.1, 3: 1.4, 4: 1.2}, 4)
    assert ranked["rank"].to_dict() == {3: 1, 4: 2, 2: 3, 1: 4}
    assert ranked["score"].to_dict() == {1: -0.3, 2: -0.1, 3: 1.4, 4: 1.2}


@pytest.mark.parametrize(
    ("markets", "reporting", "alerts"),
    [(1, 1, 1), (3, 3, 3), (5, 5, 5), (8, 8, 5), (12, 12, 5), (3, 8, 3), (2, 3, 2)],
)
def test_k_is_the_smaller_of_five_and_the_markets_reporting(
    markets: int, reporting: int, alerts: int
) -> None:
    ranked = top_k_alerts(_scored({m: m / 100 for m in range(1, markets + 1)}), reporting)
    assert int(ranked["is_alert"].sum()) == alerts
    assert sorted(ranked["rank"]) == list(range(1, markets + 1))
    assert ranked.sort_values("rank")["is_alert"].is_monotonic_decreasing


def test_unscored_markets_still_count_towards_k() -> None:
    # 6 markets report but only 4 can be scored: K is 5, so 4 alerts
    assert int(top_k_alerts(_scored({1: 0.1, 2: 0.2, 3: 0.3, 4: 0.4}), 6)["is_alert"].sum()) == 4


def test_one_month_at_a_time() -> None:
    scored = pd.DataFrame(
        {"market_id": [1, 1], "month": ["2024-01", "2024-02"], "score": 0.1, "source": "rule"}
    )
    with pytest.raises(ValueError, match="one month"):
        top_k_alerts(scored, 2)


@pytest.mark.parametrize(
    ("scored", "markets_reporting", "message"),
    [
        (
            pd.DataFrame({"market_id": [1, 1], "month": "2024-01", "score": [0.1, 0.2]}),
            2,
            "one row",
        ),
        (pd.DataFrame({"market_id": [1], "month": "2024-01", "score": [np.nan]}), 1, "score"),
        (pd.DataFrame({"market_id": [1, 2], "month": "2024-01", "score": [0.1, 0.2]}), 1, "only 1"),
        (pd.DataFrame({"market_id": [1], "month": "2024-01"}), 1, "score"),
    ],
)
def test_bad_input_is_refused(scored: pd.DataFrame, markets_reporting: int, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        top_k_alerts(scored, markets_reporting)


def test_empty_month_returns_an_empty_table_with_the_new_columns() -> None:
    empty = pd.DataFrame(
        {
            "market_id": pd.Series(dtype="int64"),
            "month": pd.Series(dtype="object"),
            "score": pd.Series(dtype="float64"),
            "source": pd.Series(dtype="object"),
        }
    )
    ranked = top_k_alerts(empty, 3)
    assert list(ranked.columns) == ["market_id", "month", "score", "source", "rank", "is_alert"]
    assert ranked.empty


def test_input_is_not_changed_and_the_index_is_kept() -> None:
    scored = _scored({7: 0.2, 3: 0.9}).set_axis([10, 20])
    before = scored.copy()
    ranked = top_k_alerts(scored, 2)
    pd.testing.assert_frame_equal(scored, before)
    assert ranked.index.tolist() == [10, 20]


def test_ranking_does_not_depend_on_row_order() -> None:
    scores = {m: round((m * 37 % 11) / 10, 1) for m in range(1, 14)}  # many ties
    first = top_k_alerts(_scored(scores), 13).set_index("market_id")["rank"]
    shuffled = _scored(scores).sample(frac=1, random_state=3)
    second = top_k_alerts(shuffled, 13).set_index("market_id")["rank"]
    assert first.to_dict() == second.to_dict()


def test_matches_the_stream_1_stub_month_by_month(sample_features: pd.DataFrame) -> None:
    rng = np.random.default_rng(42)
    for month, rows in sample_features.groupby("month"):
        scored = rows[["market_id", "month"]].assign(
            score=rng.choice([-0.2, 0.0, 0.1, 0.1, 0.5, 1.3], len(rows)), source="rule"
        )
        got = top_k_alerts(scored, len(rows))
        expected = stream3_stub.top_k_alerts(scored, len(rows))
        pd.testing.assert_frame_equal(got, expected, obj=str(month))
