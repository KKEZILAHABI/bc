"""Reliability check of the model score, for the report only.

No calibration is built, so the field is called `score` and never `probability`.
"""

import numpy as np
import pandas as pd

CALIBRATION_IMPLEMENTED = False


def reliability_table(y_true, p, n_bins: int = 5) -> pd.DataFrame:
    """Equal-count bins by score: mean score against the observed spike rate."""
    y = np.asarray(y_true, dtype="float64")
    p = np.asarray(p, dtype="float64")
    if len(y) != len(p) or len(y) == 0:
        raise ValueError("y_true and p must be non-empty and the same length")
    if np.isnan(y).any() or np.isnan(p).any():
        raise ValueError("y_true and p must not contain NaN")
    order = np.argsort(p, kind="mergesort")
    rows = []
    for number, idx in enumerate(np.array_split(order, min(n_bins, len(y))), start=1):
        rows.append(
            {
                "bin": number,
                "n": len(idx),
                "n_positives": int(y[idx].sum()),
                "mean_score": float(p[idx].mean()),
                "observed_rate": float(y[idx].mean()),
            }
        )
    table = pd.DataFrame(rows)
    table["gap"] = table["observed_rate"] - table["mean_score"]
    return table


def calibration_summary(y_true, p, n_bins: int = 5) -> dict:
    y = np.asarray(y_true, dtype="float64")
    p = np.asarray(p, dtype="float64")
    table = reliability_table(y, p, n_bins)
    return {
        "n": int(len(y)),
        "n_positives": int(y.sum()),
        "base_rate": float(y.mean()),
        "mean_score": float(p.mean()),
        "bias": float(p.mean() - y.mean()),  # above 0: scores run higher than reality
        "brier": float(np.mean((p - y) ** 2)),
        "ece": float((table["n"] * table["gap"].abs()).sum() / len(y)),
        "calibration_implemented": CALIBRATION_IMPLEMENTED,
    }
