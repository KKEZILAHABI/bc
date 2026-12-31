"""The four Stream 3 functions of contract 3. Stream 1 imports them from here.

apply_gate(features)                      -> market_id, month, route, reason
model_predict(features, artifact_path)    -> market_id, month, score
top_k_alerts(scored, markets_reporting)   -> scored rows plus rank, is_alert
train_model(features, artifact_path)      -> {model, params, n_rows, n_positive, best_iteration}
"""

from stream_3.gate import apply_gate
from stream_3.model import model_predict, train_model
from stream_3.ranking import top_k_alerts

__all__ = ["apply_gate", "model_predict", "top_k_alerts", "train_model"]
