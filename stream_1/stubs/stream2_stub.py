"""Stand-in for stream_2/contract_api.py, with the functions of contract 3.

build_features, label_market_months and rule_predict are complete and follow contract 1.
evaluate is complete except pr_auc and brier, which are always null.
"""

import numpy as np
import pandas as pd

from stream_1.common.months import shift_month

KEY = ["market_id", "month"]
LAGS = (1, 3, 6)
LABEL_MONTHS = (1, 2, 3)
SPIKE_FACTOR = 1.15
MAX_ALERTS = 5


def build_features(prices: pd.DataFrame, markets: pd.DataFrame) -> pd.DataFrame:
    """Complete. One row per market-month in prices: market_id, month, then the nine features."""
    unknown = sorted(set(prices["market_id"]) - set(markets["market_id"]))
    if unknown:
        raise ValueError(f"markets without coordinates: {unknown}")
    price = prices["price_kes_per_kg"]
    features = prices[KEY].copy()
    for lag in LAGS:
        old_price = _price_at(prices, -lag)
        features[f"chg_{lag}m"] = (price - old_price) / old_price
    features["month_of_year"] = features["month"].str[5:].astype("int64")
    places = markets.set_index("market_id")
    for column in ("latitude", "longitude"):
        features[column] = features["market_id"].map(places[column])
    for lag in LAGS:
        features[f"miss_chg_{lag}m"] = features[f"chg_{lag}m"].isna().astype("int64")
    return features


def label_market_months(prices: pd.DataFrame) -> pd.DataFrame:
    """Complete. market_id, month, label: 1, 0, or null when there is no future price."""
    future = pd.concat([_price_at(prices, offset) for offset in LABEL_MONTHS], axis=1)
    highest = future.max(axis=1)  # ignores missing months; null if all three are missing
    spiked = (highest >= SPIKE_FACTOR * prices["price_kes_per_kg"]).astype("float64")
    return prices[KEY].assign(label=spiked.where(highest.notna()))


def rule_predict(features: pd.DataFrame) -> pd.DataFrame:
    """Complete. market_id, month, score (= chg_3m, unclipped), without rows that lack chg_3m."""
    scored = features[features["chg_3m"].notna()]
    return scored[KEY].assign(score=scored["chg_3m"])


def evaluate(predictions: pd.DataFrame, outcomes: pd.DataFrame, window_label: str) -> pd.DataFrame:
    """Complete except pr_auc and brier, which are ALWAYS NULL here. One row per metric.

    A ratio with nothing to divide by is null.
    """
    joined = predictions.merge(
        outcomes[[*KEY, "label"]], on=KEY, how="left", validate="one_to_one", indicator=True
    )
    if (joined["_merge"] != "both").any():
        raise ValueError("predictions hold market-months that are not in outcomes")
    alert_labels = joined.loc[joined["rank"] <= joined["k"], "label"].dropna()
    labels = outcomes["label"].dropna()
    hits = alert_labels.sum()
    positives = labels.sum()
    metrics = {
        "precision_at_k": _ratio(hits, len(alert_labels)),
        "recall_at_k": _ratio(hits, positives),
        "pr_auc": np.nan,
        "brier": np.nan,
        "base_rate": _ratio(positives, len(labels)),
        "n_alerts": len(alert_labels),
        "n_positive": positives,
        "n_months": outcomes["month"].nunique(),
        # A market reports if it has a price, so rows with a null label count here
        "n_months_cap_binds": (outcomes.groupby("month").size() > MAX_ALERTS).sum(),
    }
    return pd.DataFrame(
        {
            "window_label": window_label,
            "metric": list(metrics),
            "value": np.array(list(metrics.values()), dtype="float64"),
        }
    )


def _price_at(prices: pd.DataFrame, offset: int) -> pd.Series:
    """For each row, the same market's price exactly this many calendar months away, or null."""
    shifted = {month: shift_month(month, offset) for month in prices["month"].unique()}
    wanted = pd.DataFrame({"market_id": prices["market_id"], "month": prices["month"].map(shifted)})
    found = wanted.merge(prices, on=KEY, how="left", validate="one_to_one")
    return found["price_kes_per_kg"].set_axis(prices.index)


def _ratio(part: float, whole: float) -> float:
    return part / whole if whole else np.nan
