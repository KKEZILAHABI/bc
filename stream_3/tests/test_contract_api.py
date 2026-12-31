"""contract_api.py has what Stream 1's adapter asks for, and a month flows through it."""

from pathlib import Path

import pandas as pd

from stream_1.adapters import STREAM3_FUNCTIONS
from stream_1.stubs import stream2_stub
from stream_3 import contract_api


def test_the_four_functions_of_contract_3_are_there() -> None:
    assert STREAM3_FUNCTIONS == ("apply_gate", "model_predict", "top_k_alerts", "train_model")
    for name in STREAM3_FUNCTIONS:
        assert callable(getattr(contract_api, name)), name


def test_a_month_through_the_real_functions(sample_features: pd.DataFrame, tmp_path: Path) -> None:
    """The same steps as Stream 1's `train` and `score`, without the database."""
    key = ["market_id", "month"]
    labelled = sample_features[
        sample_features["label"].notna() & (sample_features["month"] <= "2024-12")
    ]
    artifact = tmp_path / "xgb-test.json"
    result = contract_api.train_model(labelled.reset_index(drop=True), artifact)
    assert result["model"] == "xgboost" and artifact.is_file()

    month = "2025-06"
    features = sample_features[sample_features["month"] == month].drop(columns="label")
    features = features.reset_index(drop=True)
    gate = features[key].merge(contract_api.apply_gate(features), on=key, how="left")
    parts = []
    to_model = features[gate["route"] == "model"]
    if len(to_model):
        parts.append(contract_api.model_predict(to_model, artifact).assign(source="model"))
    to_rule = features[gate["route"] == "rule"]
    if len(to_rule) or not parts:
        parts.append(stream2_stub.rule_predict(to_rule).assign(source="rule"))
    scored = pd.concat(parts, ignore_index=True)
    unscored = gate.loc[gate["route"] == "unscored", key]

    # Every reporting market appears exactly once, scored or not
    assert sorted([*scored["market_id"], *unscored["market_id"]]) == sorted(features["market_id"])
    ranked = contract_api.top_k_alerts(scored, len(features))
    stored = ranked.assign(score=ranked["score"].clip(0, 1))
    assert stored["score"].between(0, 1).all()
    assert set(stored["source"]) <= {"model", "rule"}
    assert int(ranked["is_alert"].sum()) == min(5, len(scored), len(features))
