"""The completeness gate (contract 1): who goes to the model, the rule, or nowhere."""

import numpy as np
import pandas as pd

from stream_3.columns import KEY, LAG_COLUMNS, require_columns

# Share of the three lags that may be missing. 0.34 means at most one of three.
MAX_SHARE_MISSING = 0.34
REASON_NO_HISTORY = "no_price_history"
REASON_NO_PRICE_3_MONTHS_AGO = "no_price_3_months_ago"


def apply_gate(features: pd.DataFrame) -> pd.DataFrame:
    """Return market_id, month, route (model, rule, unscored) and reason (null unless unscored).

    0 or 1 lags missing -> model. 2 missing and chg_3m present -> rule.
    Otherwise unscored: no_price_history if all three are missing, else no_price_3_months_ago.
    """
    require_columns(features, [*KEY, *LAG_COLUMNS], "features")
    missing = features[LAG_COLUMNS].isna()
    to_model = missing.mean(axis=1) <= MAX_SHARE_MISSING + 1e-12
    to_rule = ~to_model & ~missing["chg_3m"]
    unscored = ~to_model & ~to_rule
    reason = np.where(missing.all(axis=1), REASON_NO_HISTORY, REASON_NO_PRICE_3_MONTHS_AGO)
    return features[KEY].assign(
        route=np.select([to_model, to_rule], ["model", "rule"], "unscored"),
        reason=pd.Series(reason, index=features.index, dtype=object).where(unscored, None),
    )
