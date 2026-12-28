"""Stand-in for stream_3/contract_api.py, with the functions of contract 3.

apply_gate and top_k_alerts are complete and follow contract 1.
model_predict and train_model are FAKE. Never present their output as results.
"""

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

KEY = ["market_id", "month"]
LAG_COLUMNS = ["chg_1m", "chg_3m", "chg_6m"]
MAX_SHARE_MISSING = 0.34
MAX_ALERTS = 5


def apply_gate(features: pd.DataFrame) -> pd.DataFrame:
    """Complete. market_id, month, route (model, rule, unscored), reason (null unless unscored)."""
    missing = features[LAG_COLUMNS].isna()
    to_model = missing.mean(axis=1) <= MAX_SHARE_MISSING
    to_rule = ~to_model & ~missing["chg_3m"]
    unscored = ~to_model & ~to_rule
    reason = np.where(missing.all(axis=1), "no_price_history", "no_price_3_months_ago")
    return features[KEY].assign(
        route=np.select([to_model, to_rule], ["model", "rule"], "unscored"),
        reason=pd.Series(reason, index=features.index, dtype=object).where(unscored, None),
    )


def model_predict(features: pd.DataFrame, artifact_path: str | Path) -> pd.DataFrame:
    """FAKE: 0.26 + 0.5 x chg_1m, clipped to 0 to 1. Not a model; the artifact is not read."""
    score = (0.26 + 0.5 * features["chg_1m"].fillna(0)).clip(0, 1)
    return features[KEY].assign(score=score)


def top_k_alerts(scored: pd.DataFrame, markets_reporting: int) -> pd.DataFrame:
    """Complete. The same rows of one month, plus rank and is_alert. Scores stay unclipped."""
    if scored["month"].nunique() > 1:
        raise ValueError("top_k_alerts ranks one month at a time")
    order = scored.sort_values(["score", "market_id"], ascending=[False, True]).index
    rank = pd.Series(np.arange(1, len(scored) + 1, dtype="int64"), index=order)
    ranked = scored.assign(rank=rank)
    return ranked.assign(is_alert=ranked["rank"] <= min(MAX_ALERTS, markets_reporting))


def train_model(features: pd.DataFrame, artifact_path: str | Path) -> dict[str, Any]:
    """FAKE: trains nothing. Writes a small JSON file that says it is a stub."""
    note = {"stub": True, "note": "Fake artifact from stream3_stub.train_model, not a model"}
    Path(artifact_path).write_text(json.dumps(note, indent=2) + "\n")
    labels = features["label"].dropna()
    return {
        "model": "stub",
        "params": {},
        "n_rows": len(labels),
        "n_positive": int(labels.sum()),
        "best_iteration": None,
    }
