"""The complete stubs against contract 1, the fake ones, and the golden numbers with a label."""

import json
from itertools import product
from pathlib import Path

import pandas as pd
import pytest

from stream_1.adapters import stream2
from stream_1.ingest.clean import clean
from stream_1.ingest.sources import load_markets, load_pinned
from stream_1.stubs import stream2_stub, stream3_stub

MARKETS = pd.DataFrame(
    {"market_id": [1, 2], "name": ["A", "B"], "latitude": [-1.0, -2.0], "longitude": [36.0, 37.0]}
)


def _prices(*rows: tuple[int, str, float]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=["market_id", "month", "price_kes_per_kg"])


# Golden numbers


@pytest.fixture(scope="module")
def golden_labels() -> pd.DataFrame:
    data = clean(load_pinned().table(), load_markets())
    return stream2().label_market_months(data.prices).dropna(subset="label")


def test_golden_labels(golden_labels: pd.DataFrame) -> None:
    assert len(golden_labels) == 1209
    assert golden_labels["label"].sum() == 313
    assert round(100 * golden_labels["label"].mean(), 2) == 25.89


def test_golden_seasons(golden_labels: pd.DataFrame) -> None:
    season = golden_labels["month"].str[5:]
    labels = golden_labels["label"]
    assert round(100 * labels[season.isin(["02", "03"])].mean(), 2) == 47.96
    assert round(100 * labels[season == "07"].mean(), 2) == 3.96


# Features, labels and the rule


def test_a_gap_month_gives_a_missing_lag_not_the_previous_row() -> None:
    # 2024-03 is missing for market 1; market 2 has it, and must not be used instead
    prices = _prices(
        (1, "2023-12", 80.0),
        (1, "2024-01", 100.0),
        (1, "2024-02", 50.0),
        (1, "2024-04", 120.0),
        (2, "2024-03", 10.0),
    )
    features = stream2_stub.build_features(prices, MARKETS)
    row = features[(features["market_id"] == 1) & (features["month"] == "2024-04")].iloc[0]
    assert pd.isna(row["chg_1m"])
    assert row["chg_3m"] == pytest.approx(0.2)
    assert pd.isna(row["chg_6m"])
    assert [row["miss_chg_1m"], row["miss_chg_3m"], row["miss_chg_6m"]] == [1, 0, 1]
    assert [row["month_of_year"], row["latitude"], row["longitude"]] == [4, -1.0, 36.0]


def test_lags_cross_the_year_and_do_not_depend_on_row_order() -> None:
    prices = _prices((1, "2024-01", 60.0), (1, "2023-07", 40.0), (1, "2023-12", 50.0))
    features = stream2_stub.build_features(prices, MARKETS)
    assert features["month"].tolist() == ["2024-01", "2023-07", "2023-12"]
    assert features["chg_1m"].iloc[0] == pytest.approx(0.2)
    assert features["chg_6m"].iloc[0] == pytest.approx(0.5)
    assert features[["chg_1m", "chg_3m", "chg_6m"]].iloc[1:].isna().all(axis=None)


def test_features_refuse_an_unknown_market() -> None:
    with pytest.raises(ValueError, match=r"without coordinates: \[9\]"):
        stream2_stub.build_features(_prices((9, "2024-01", 60.0)), MARKETS)


def test_label_uses_the_highest_of_the_future_months_that_exist() -> None:
    prices = _prices(
        (1, "2024-01", 100.0),  # only 2024-04 exists: 120
        (1, "2024-04", 120.0),  # 2024-05 and 2024-06: 130 is below 138
        (1, "2024-05", 130.0),
        (1, "2024-06", 90.0),  # 2024-10 is four months away
        (1, "2024-10", 200.0),
    )
    labels = stream2_stub.label_market_months(prices)["label"]
    assert labels.iloc[:3].tolist() == [1.0, 0.0, 0.0]
    assert labels.iloc[3:].isna().all()


def test_rule_is_unclipped_and_leaves_out_rows_without_chg_3m() -> None:
    features = pd.DataFrame(
        {"market_id": [1, 2, 3], "month": "2024-01", "chg_3m": [-0.4, None, 1.7]}
    )
    rule = stream2_stub.rule_predict(features)
    assert rule.values.tolist() == [[1, "2024-01", -0.4], [3, "2024-01", 1.7]]


# Evaluate


def test_evaluate_hand_worked_two_months() -> None:
    """Month 1: 6 markets report, 5 alerts. Month 2: 3 report, K is 3, only 2 are scored.

    Judged alerts: 5 in month 1 and 1 in month 2 (the other label is null), so 6.
    Alerts that spiked: markets 1 and 2 in month 1, market 1 in month 2, so 3.
    Spikes: those 3, market 6 in month 1 (ranked 6th) and market 3 in month 2 (unscored), so 5.
    Labelled market-months: 6 + 2 = 8.
    """
    first, second = "2024-01", "2024-02"
    predictions = pd.DataFrame(
        [(m, first, 1 - m / 10, m, 5, "model") for m in range(1, 7)]
        + [(1, second, 0.9, 1, 3, "model"), (2, second, 0.1, 2, 3, "rule")],
        columns=["market_id", "month", "score", "rank", "k", "source"],
    )
    outcomes = pd.DataFrame(
        [(m, first, label) for m, label in enumerate([1, 1, 0, 0, 0, 1], start=1)]
        + [(1, second, 1), (2, second, None), (3, second, 1)],
        columns=["market_id", "month", "label"],
    )
    result = stream2_stub.evaluate(predictions, outcomes, "matured_6m_to_2024-02")
    assert list(result.columns) == ["window_label", "metric", "value"]
    assert set(result["window_label"]) == {"matured_6m_to_2024-02"}
    values = result.set_index("metric")["value"]
    assert values.drop(["pr_auc", "brier"]).to_dict() == pytest.approx(
        {
            "precision_at_k": 3 / 6,
            "recall_at_k": 3 / 5,
            "base_rate": 5 / 8,
            "n_alerts": 6,
            "n_positive": 5,
            "n_months": 2,
            "n_months_cap_binds": 1,
        }
    )
    assert values[["pr_auc", "brier"]].isna().all()

    # Without the unscored spike, recall would be higher
    scored_only = outcomes[~((outcomes["month"] == second) & (outcomes["market_id"] == 3))]
    higher = stream2_stub.evaluate(predictions, scored_only, "x").set_index("metric")["value"]
    assert higher["recall_at_k"] == pytest.approx(3 / 4)


def test_evaluate_without_spikes_and_with_an_unknown_prediction() -> None:
    predictions = pd.DataFrame(
        [(1, "2024-01", 0.5, 1, 1, "rule")],
        columns=["market_id", "month", "score", "rank", "k", "source"],
    )
    outcomes = pd.DataFrame([(1, "2024-01", 0.0)], columns=["market_id", "month", "label"])
    values = stream2_stub.evaluate(predictions, outcomes, "x").set_index("metric")["value"]
    assert values["precision_at_k"] == 0
    assert pd.isna(values["recall_at_k"])
    with pytest.raises(ValueError, match="not in outcomes"):
        stream2_stub.evaluate(predictions, outcomes.assign(market_id=2), "x")


# Gate and ranking

GATE = {
    # (chg_1m, chg_3m, chg_6m) missing: (route, reason)
    (False, False, False): ("model", None),
    (True, False, False): ("model", None),
    (False, True, False): ("model", None),
    (False, False, True): ("model", None),
    (True, False, True): ("rule", None),
    (True, True, False): ("unscored", "no_price_3_months_ago"),
    (False, True, True): ("unscored", "no_price_3_months_ago"),
    (True, True, True): ("unscored", "no_price_history"),
}


def test_gate_all_eight_combinations() -> None:
    combinations = list(product([False, True], repeat=3))
    features = pd.DataFrame(
        [[None if missing else 0.1 for missing in row] for row in combinations],
        columns=["chg_1m", "chg_3m", "chg_6m"],
        dtype="float64",
    ).assign(market_id=range(8), month="2024-01")
    gate = stream3_stub.apply_gate(features)
    assert list(gate.columns) == ["market_id", "month", "route", "reason"]
    assert len(GATE) == 8
    for combination, route, reason in zip(combinations, gate["route"], gate["reason"], strict=True):
        assert (route, reason) == GATE[combination], combination


def _ranked(scores: dict[int, float], markets_reporting: int) -> pd.DataFrame:
    scored = pd.DataFrame(
        {"market_id": list(scores), "month": "2024-01", "score": scores.values(), "source": "rule"}
    )
    return stream3_stub.top_k_alerts(scored, markets_reporting).set_index("market_id")


def test_ties_go_to_the_lowest_market_id() -> None:
    ranked = _ranked({30: 0.5, 10: 0.5, 20: 0.9}, 3)
    assert ranked["rank"].to_dict() == {20: 1, 10: 2, 30: 3}


def test_negative_scores_keep_their_order_after_clipping() -> None:
    ranked = _ranked({1: -0.3, 2: -0.1, 3: 1.4, 4: 1.2}, 4)
    assert ranked["rank"].to_dict() == {3: 1, 4: 2, 2: 3, 1: 4}
    assert ranked["score"].to_dict() == {1: -0.3, 2: -0.1, 3: 1.4, 4: 1.2}
    stored = ranked.assign(score=ranked["score"].clip(0, 1)).sort_values("rank")
    assert stored["score"].tolist() == [1, 1, 0, 0]
    assert stored.index.tolist() == [3, 4, 2, 1]


def test_k_is_capped_at_five_and_at_the_markets_reporting() -> None:
    seven = _ranked({market: market / 10 for market in range(1, 8)}, 7)
    assert sorted(seven.index[seven["is_alert"]]) == [3, 4, 5, 6, 7]
    # 3 markets report but one cannot be scored: K is 3, with 2 alerts
    assert _ranked({1: 0.1, 2: 0.2}, 3)["is_alert"].tolist() == [True, True]
    assert _ranked({1: 0.1, 2: 0.2, 3: 0.3}, 2)["is_alert"].tolist() == [False, True, True]


def test_ranking_refuses_two_months() -> None:
    scored = pd.DataFrame(
        {"market_id": 1, "month": ["2024-01", "2024-02"], "score": 0.1, "source": "rule"}
    )
    with pytest.raises(ValueError, match="one month"):
        stream3_stub.top_k_alerts(scored, 1)


# The fake functions


def test_fake_model_formula() -> None:
    features = pd.DataFrame(
        {"market_id": [1, 2, 3, 4], "month": "2024-01", "chg_1m": [0.1, None, 9.0, -0.9]}
    )
    scores = stream3_stub.model_predict(features, "unused.json")["score"]
    assert scores.tolist() == pytest.approx([0.31, 0.26, 1.0, 0.0])


def test_fake_training_says_it_is_a_stub(tmp_path: Path) -> None:
    path = tmp_path / "stub.json"
    result = stream3_stub.train_model(pd.DataFrame({"label": [1.0, 0.0, 1.0, None]}), path)
    assert json.loads(path.read_text())["stub"] is True
    assert result == {
        "model": "stub",
        "params": {},
        "n_rows": 3,
        "n_positive": 2,
        "best_iteration": None,
    }
