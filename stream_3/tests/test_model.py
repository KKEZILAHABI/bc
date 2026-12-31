"""Training and scoring: time order, determinism, artifact, missing values."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from stream_3.columns import MODEL_FEATURES
from stream_3.model import GAP_MONTHS, model_predict, time_ordered_split, train_model


@pytest.fixture(scope="module")
def rows(sample_features: pd.DataFrame) -> pd.DataFrame:
    """What Stream 1 hands to train_model for `train --month 2025-03`: labelled, up to 2024-12."""
    usable = sample_features[
        sample_features["label"].notna() & (sample_features["month"] <= "2024-12")
    ]
    return usable.reset_index(drop=True)


@pytest.fixture(scope="module")
def trained(rows: pd.DataFrame, tmp_path_factory: pytest.TempPathFactory) -> tuple[dict, Path]:
    path = tmp_path_factory.mktemp("models") / "xgb-test.json"
    return train_model(rows, path), path


def test_split_is_time_ordered_with_a_gap(rows: pd.DataFrame) -> None:
    train, val = time_ordered_split(rows)
    last_train = pd.Period(train["month"].max(), freq="M")
    first_val = pd.Period(val["month"].min(), freq="M")
    assert last_train + GAP_MONTHS < first_val  # no training label reaches a validation month
    assert set(train["month"]).isdisjoint(val["month"])
    assert val["month"].max() == rows["month"].max()  # validation is the most recent part
    assert train["label"].nunique() == 2 and val["label"].nunique() == 2


def test_split_refuses_one_class_and_too_few_months(rows: pd.DataFrame) -> None:
    with pytest.raises(ValueError, match="one class"):
        time_ordered_split(rows.assign(label=0.0))
    with pytest.raises(ValueError, match="not enough months"):
        time_ordered_split(rows[rows["month"] == rows["month"].iloc[0]])


def test_training_returns_what_stream_1_stores(
    trained: tuple[dict, Path], rows: pd.DataFrame
) -> None:
    result, path = trained
    assert set(result) == {"model", "params", "n_rows", "n_positive", "best_iteration"}
    assert result["model"] == "xgboost"
    assert result["n_rows"] == len(rows) and result["n_positive"] == int(rows["label"].sum())
    assert isinstance(result["best_iteration"], int) and result["best_iteration"] >= 0
    json.dumps(result["params"])  # must be storable as JSON
    assert result["params"]["random_state"] == 42
    assert result["params"]["max_depth"] <= 3 and result["params"]["reg_alpha"] > 0
    assert path.is_file()


def test_artifact_is_native_xgboost_json(trained: tuple[dict, Path]) -> None:
    _, path = trained
    payload = json.loads(path.read_text())
    assert "learner" in payload and "version" in payload


def test_training_is_deterministic(
    rows: pd.DataFrame, trained: tuple[dict, Path], tmp_path: Path
) -> None:
    _, first = trained
    second = tmp_path / "again.json"
    train_model(rows, second)
    a = model_predict(rows, first)["score"].to_numpy()
    b = model_predict(rows, second)["score"].to_numpy()
    assert np.array_equal(a, b)


def test_training_does_not_depend_on_row_order(
    rows: pd.DataFrame, trained: tuple[dict, Path], tmp_path: Path
) -> None:
    path = tmp_path / "shuffled.json"
    train_model(rows.sample(frac=1, random_state=9), path)
    got = model_predict(rows, path)["score"].to_numpy()
    assert np.allclose(got, model_predict(rows, trained[1])["score"].to_numpy())


def test_predictions_have_the_contract_shape(
    trained: tuple[dict, Path], sample_features: pd.DataFrame
) -> None:
    _, path = trained
    features = sample_features[sample_features["month"] == "2026-09"]
    predicted = model_predict(features, path)
    assert list(predicted.columns) == ["market_id", "month", "score"]
    assert predicted["market_id"].tolist() == features["market_id"].tolist()
    assert predicted["score"].between(0, 1).all() and predicted["score"].dtype == "float64"


def test_missing_lags_are_scored_not_dropped(trained: tuple[dict, Path]) -> None:
    features = pd.DataFrame(
        {
            "market_id": [1, 2],
            "month": "2024-06",
            "chg_1m": [np.nan, 0.1],
            "chg_3m": [0.2, np.nan],
            "chg_6m": [0.3, 0.1],
            "month_of_year": 6,
            "latitude": -1.0,
            "longitude": 36.0,
            "miss_chg_1m": [1, 0],
            "miss_chg_3m": [0, 1],
            "miss_chg_6m": [0, 0],
        }
    )
    assert model_predict(features, trained[1])["score"].notna().all()


def test_empty_input_gives_an_empty_table(
    trained: tuple[dict, Path], sample_features: pd.DataFrame
) -> None:
    predicted = model_predict(sample_features.iloc[:0], trained[1])
    assert predicted.empty and list(predicted.columns) == ["market_id", "month", "score"]


def test_training_refuses_unlabelled_or_incomplete_rows(rows: pd.DataFrame, tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="0 or 1"):
        train_model(rows.assign(label=rows["label"].where(rows.index > 0)), tmp_path / "x.json")
    with pytest.raises(ValueError, match="missing columns"):
        train_model(rows.drop(columns="chg_6m"), tmp_path / "x.json")


def test_a_stub_artifact_is_refused(tmp_path: Path, sample_features: pd.DataFrame) -> None:
    stub = tmp_path / "stub.json"
    stub.write_text(json.dumps({"stub": True}))
    with pytest.raises(ValueError, match="stub"):
        model_predict(sample_features.head(3), stub)


def test_model_uses_only_the_contract_features(
    trained: tuple[dict, Path], sample_features: pd.DataFrame
) -> None:
    extra = sample_features.head(5).assign(rainfall=99.0, label=1.0)
    plain = sample_features.head(5)
    got = model_predict(extra, trained[1])["score"].to_numpy()
    assert np.array_equal(got, model_predict(plain, trained[1])["score"].to_numpy())
    assert MODEL_FEATURES == list(sample_features.columns[2:11])
