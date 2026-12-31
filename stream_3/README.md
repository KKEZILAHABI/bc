# Stream 3: gate, XGBoost model and top-K ranking

Owner: Dan. Stream 3 supplies four pure functions (tables in, tables out, no database). Stream 1 calls
them through `stream_3/contract_api.py` and does all the database work (contract 3).

| File | Holds |
| :-- | :-- |
| `contract_api.py` | The four functions of contract 3: `apply_gate`, `model_predict`, `top_k_alerts`, `train_model` |
| `gate.py` | Completeness gate, threshold 0.34: at most one of the three lags may be missing |
| `model.py` | Time-ordered split, regularised XGBoost with early stopping, saving and loading the model |
| `ranking.py` | Rank by score (highest first), then market_id (lowest first); K = min(5, markets reporting) |
| `calibration.py` | Reliability check of the model score, for the report only |
| `columns.py` | Column names of contracts 1 and 4 |
| `tests/` | 46 tests; they need no database and use `contracts/samples/features.parquet` |

## Behaviour to know

* `train_model` takes rows with a 0 or 1 label, sorts them by market and month, validates on the last
  quarter of the months (training stops 3 months before it), stops early, uses seed 42, and writes native
  XGBoost JSON to the path it is given. It returns `model`, `params`, `n_rows`, `n_positive`,
  `best_iteration`. It never promotes anything.
* `model_predict` takes only the rows the gate sent to `model`. A missing lag is not an error: XGBoost
  handles it. Scores are a risk score, **not** a probability. No calibration is built.
* `top_k_alerts` ranks one month and leaves scores unclipped; Stream 1 clips after ranking.
* The tests compare the gate and the ranking with `stream_1/stubs/stream3_stub.py`.

## Tests

```bash
docker compose run --rm api pytest stream_3
docker compose run --rm api ruff check .
```
