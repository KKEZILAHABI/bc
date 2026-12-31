"""Top-K ranking (contract 1): the one place where rank and is_alert are set."""

import numpy as np
import pandas as pd

from stream_3.columns import require_columns

MAX_ALERTS = 5


def top_k_alerts(scored: pd.DataFrame, markets_reporting: int) -> pd.DataFrame:
    """Return the same rows of ONE month plus rank (1, 2, ...) and is_alert.

    Order: score highest first, then market_id lowest first. Scores are not changed or clipped.
    K = min(5, markets_reporting). Markets that could not be scored still count in
    markets_reporting, so there can be fewer alerts than K.
    """
    require_columns(scored, ["market_id", "month", "score"], "scored rows")
    if scored["month"].nunique() > 1:
        raise ValueError("top_k_alerts ranks one month at a time")
    if scored["market_id"].duplicated().any():
        raise ValueError("top_k_alerts needs one row per market")
    if scored["score"].isna().any():
        raise ValueError("top_k_alerts needs a score on every row")
    if markets_reporting < len(scored):
        raise ValueError(
            f"{len(scored)} scored rows but only {markets_reporting} markets reporting"
        )
    # lexsort sorts by its LAST key first: -score (highest first), then market_id (lowest first)
    order = np.lexsort((scored["market_id"].to_numpy(), -scored["score"].to_numpy(dtype="float64")))
    rank = np.empty(len(scored), dtype="int64")
    rank[order] = np.arange(1, len(scored) + 1, dtype="int64")
    k = min(MAX_ALERTS, int(markets_reporting))
    return scored.assign(rank=rank, is_alert=rank <= k)
