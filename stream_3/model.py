"""Regularised XGBoost: time-ordered training and scoring (contract 3).

Pure functions: tables and a file path in, tables or a dictionary out. No database.
"""

import json
from pathlib import Path
from typing import Any

import pandas as pd
from xgboost import XGBClassifier

from stream_3.columns import KEY, MODEL_FEATURES, require_columns

SEED = 42
EARLY_STOPPING_ROUNDS = 30
VAL_FRACTION = 0.25  # last quarter of the labelled months is the validation set
GAP_MONTHS = 3  # a label looks 3 months ahead, so training stops 3 months before validation
PARAMS: dict[str, Any] = {
    "n_estimators": 500,  # upper bound: early stopping picks the real number
    "max_depth": 2,  # shallow trees
    "learning_rate": 0.05,
    "min_child_weight": 5,
    "subsample": 0.8,
    "colsample_bytree": 0.8,
    "reg_alpha": 1.0,  # L1
    "reg_lambda": 5.0,  # L2
    "gamma": 0.5,
}


def time_ordered_split(
    rows: pd.DataFrame, val_fraction: float = VAL_FRACTION, gap_months: int = GAP_MONTHS
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Validation = the last months; training = rows at least `gap_months` before them.

    Never shuffles across time. Raises if either part is empty or has one class.
    """
    months = sorted(rows["month"].unique())
    n_val = max(1, int(round(len(months) * val_fraction)))
    if n_val >= len(months):
        raise ValueError("not enough months to split into training and validation")
    val_months = months[-n_val:]
    cutoff = pd.Period(val_months[0], freq="M") - gap_months
    train = rows[pd.PeriodIndex(rows["month"], freq="M") < cutoff]
    val = rows[rows["month"].isin(val_months)]
    for name, part in (("training", train), ("validation", val)):
        if part.empty:
            raise ValueError(f"the {name} part is empty")
        if part["label"].nunique() < 2:
            raise ValueError(
                f"the {name} part has only one class, so it cannot train or stop early"
            )
    return train.reset_index(drop=True), val.reset_index(drop=True)


def train_model(features: pd.DataFrame, artifact_path: str | Path) -> dict[str, Any]:
    """Train on rows with a 0 or 1 label, save native XGBoost JSON, return a summary.

    Makes its own time-ordered validation split, stops early on it, and uses seed 42.
    """
    require_columns(features, [*KEY, *MODEL_FEATURES, "label"], "training rows")
    if features["label"].isna().any() or not features["label"].isin([0, 1]).all():
        raise ValueError("train_model needs rows whose label is 0 or 1")
    # Same rows in any order give the same model: XGBoost's row sampling depends on row order
    features = features.sort_values(KEY).reset_index(drop=True)
    train, val = time_ordered_split(features)
    model = XGBClassifier(
        **PARAMS,
        objective="binary:logistic",
        eval_metric="logloss",
        early_stopping_rounds=EARLY_STOPPING_ROUNDS,
        tree_method="hist",
        random_state=SEED,
        n_jobs=1,
    )
    model.fit(
        train[MODEL_FEATURES],
        train["label"].astype(int),
        eval_set=[(val[MODEL_FEATURES], val["label"].astype(int))],
        verbose=False,
    )
    path = Path(artifact_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(model.get_booster().save_raw(raw_format="json"))
    return {
        "model": "xgboost",
        "params": {
            **PARAMS,
            "objective": "binary:logistic",
            "random_state": SEED,
            "early_stopping_rounds": EARLY_STOPPING_ROUNDS,
            "validation_months": [val["month"].min(), val["month"].max()],
            "training_months": [train["month"].min(), train["month"].max()],
        },
        "n_rows": len(features),
        "n_positive": int(features["label"].sum()),
        "best_iteration": int(model.best_iteration),
    }


def model_predict(features: pd.DataFrame, artifact_path: str | Path) -> pd.DataFrame:
    """Return market_id, month, score (0 to 1) for the rows given. Scores are not probabilities."""
    require_columns(features, [*KEY, *MODEL_FEATURES], "features")
    model = _load(artifact_path)
    out = features[KEY].copy()
    if features.empty:
        return out.assign(score=pd.Series(dtype="float64"))
    return out.assign(score=model.predict_proba(features[MODEL_FEATURES])[:, 1].astype("float64"))


def _load(artifact_path: str | Path) -> XGBClassifier:
    path = Path(artifact_path)
    if json.loads(path.read_text()).get("stub"):
        raise ValueError(f"{path} is a stub artifact, not a trained model")
    model = XGBClassifier()
    model.load_model(path)
    return model
