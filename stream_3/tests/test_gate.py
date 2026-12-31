"""The completeness gate against contract 1 and against the Stream 1 stub."""

from itertools import product

import numpy as np
import pandas as pd
import pytest

from stream_1.stubs import stream3_stub
from stream_3.gate import apply_gate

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


def _features() -> pd.DataFrame:
    combinations = list(product([False, True], repeat=3))
    return pd.DataFrame(
        [[None if missing else 0.1 for missing in row] for row in combinations],
        columns=["chg_1m", "chg_3m", "chg_6m"],
        dtype="float64",
    ).assign(market_id=range(8), month="2024-01")


def test_all_eight_combinations() -> None:
    combinations = list(product([False, True], repeat=3))
    gate = apply_gate(_features())
    assert list(gate.columns) == ["market_id", "month", "route", "reason"]
    for combination, route, reason in zip(combinations, gate["route"], gate["reason"], strict=True):
        assert (route, reason) == GATE[combination], combination


def test_reason_is_null_unless_unscored() -> None:
    gate = apply_gate(_features())
    assert gate.loc[gate["route"] != "unscored", "reason"].isna().all()
    assert gate.loc[gate["route"] == "unscored", "reason"].notna().all()


def test_matches_the_stream_1_stub_on_the_sample_file(sample_features: pd.DataFrame) -> None:
    pd.testing.assert_frame_equal(
        apply_gate(sample_features), stream3_stub.apply_gate(sample_features)
    )


def test_gate_does_not_depend_on_row_order(sample_features: pd.DataFrame) -> None:
    shuffled = sample_features.sample(frac=1, random_state=1)
    expected = apply_gate(sample_features).set_index(["market_id", "month"])
    got = apply_gate(shuffled).set_index(["market_id", "month"])
    pd.testing.assert_frame_equal(got.loc[expected.index], expected)


def test_missing_columns_are_refused() -> None:
    with pytest.raises(ValueError, match="chg_6m"):
        apply_gate(_features().drop(columns="chg_6m"))


def test_rows_with_nan_only_in_chg_3m_still_go_to_the_model() -> None:
    features = pd.DataFrame(
        {"market_id": [1], "month": "2024-01", "chg_1m": [0.1], "chg_3m": [np.nan], "chg_6m": [0.2]}
    )
    assert apply_gate(features)["route"].tolist() == ["model"]
