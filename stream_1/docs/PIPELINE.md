# Pipeline guide

Read with contracts 1, 2 and 3. Each prompt names the sections it needs.

## A. Module layout

| Path under `stream_1/` | Holds |
| :-- | :-- |
| `common/` | settings, database connection, month arithmetic, handoff validation |
| `db/migrations/` | numbered SQL files and the runner |
| `ingest/` | reading, cleaning, HDX download |
| `adapters/` | picks the stub or the real Stream 2 and Stream 3 functions |
| `stubs/` | `stream2_stub.py`, `stream3_stub.py` |
| `pipeline/` | the command line and one module per command |
| `api/` | the FastAPI app |
| `data/raw/` | pinned CSVs, their SHA-256 checksums and download date |
| `tests/` | all tests |

## B. Ingest

* **Pinned source:** `stream_1/data/raw/wfp_food_prices_ken.csv`. Verify its SHA-256 against `CHECKSUMS.sha256` first; a mismatch is an error. Rows after 2026-09 are ignored.
* **HDX source:** ask the HDX catalogue (CKAN `package_show`, dataset `wfp-food-prices-for-kenya` on data.humdata.org) for the resource whose URL ends in `wfp_food_prices_ken.csv`, then download it. Timeout 60 seconds, 3 attempts, 10 seconds apart. After that the step fails and the next day's schedule retries.
* **Validation:** all contract columns present (extra ones allowed), and at least one row left after cleaning.
* **Writing:** insert new market-months only. If a stored price differs from the new file, keep the stored price and log the count as "revisions ignored". From HDX, only insert months at or after (latest stored month - 3), which allows late reports without touching older history.
* **`--month M`:** load months up to M. The scheduled run has no upper limit.
* **`--source pinned|hdx`:** default from `DATA_SOURCE`.
* **Status:** `success` if rows were added; `skipped` if the month is already stored and nothing is new; `waiting` if the month asked for is not in the file. Waiting is not an error (exit code 0), but later steps do not run.
* `data_checksum` is the SHA-256 of the CSV used.

## C. Stubs and adapters

* `STREAM2_IMPL` and `STREAM3_IMPL` are `stub` or `real`. Default `stub`. With `real`, a missing `contract_api.py` or function is an error. There is no automatic fallback to the stub.
* **Stream 2 stub:** `build_features`, `label_market_months` and `rule_predict` are complete and follow contract 1, because Stream 1's golden tests need them. `evaluate` is complete except `pr_auc` and `brier`, which are null.
* **Stream 3 stub:** `apply_gate` and `top_k_alerts` are complete and follow contract 1. `model_predict` is **fake**: 0.26 + 0.5 x chg_1m (a missing chg_1m counts as 0), clipped to 0 to 1. `train_model` is **fake**: it writes a small JSON file saying it is a stub.
* Versions trained by the stub have model `stub` and an ID starting `stub-` instead of `xgb-`.
* `score` refuses to use a `stub` version when `STREAM3_IMPL` is `real`.

## D. Outcomes, for month M

* Take every row in prices_monthly with month <= M-3 that has no outcome, or has a null one.
* Label it using only prices up to M. Insert, or fill a null that now has a value. Never change a 0 or 1.

## E. Score, for month M

1. Build features from prices up to M; keep month M. No prices for M: log `skipped`.
2. **Baseline set** (`rule-v1`): contract 1.
3. **Live set:** only if the active version is not `rule-v1` and M is at or after its training end + 3. Apply the gate, predict, join model and rule rows, rank, clip, store. Store unscored rows with reasons.
4. If a set already exists for that version and month, leave it alone. If both exist, log `skipped`.
5. Record a checksum of the prices up to M in `data_checksum`.

## F. Evaluate, for month M

* Matured months are those at or before M-3. Windows: the last 12 and the last 6 matured months ending at M-3. Each window also gets `_febmar` and `_rest` versions.
* Evaluate each version that has predictions in the window, and `rule-v1`, with the same function. Skip a window with no judged alerts.
* Compare like with like: `lift_over_rule` uses the rule's precision over only the months in which that version has predictions.
* Insert or update a value only if it changed. Then write the data_health row for M from the gate.

## G. Train, promote, import

* **train:** contract 3. If the version ID already exists, log `skipped`.
* **promote:** in one transaction, the active version becomes `retired` and the target becomes `active`. Rolling back is promoting a retired version. Print the newest `matured_12m` metrics of both versions first. It never blocks on metrics; the sign-off is a human one.
* **import-model:** takes an artifact path, a training window and a parameters file. Copies the artifact to the volume and registers a candidate.
* **import-evaluation:** loads an evaluation_results Parquet file after validation. `rule-v1` rows load as they are; `xgboost` rows are stored under the version given by `--xgb-version`. If that is missing or unknown, it is an error and nothing is loaded.

## H. Run, backfill, bootstrap, schedule

* **run --month M:** ingest, outcomes, score, evaluate. Stop at the first failure (exit code 1).
* **run --scheduled:** ingest everything new, then process every stored month later than the last month with a successful evaluate step, oldest first. If there is none, finish as `waiting`. This is how old alerts are never repeated as new.
* **backfill:** outcomes, score, evaluate for each stored month in the range, with trigger `backfill`. The API shows these as replayed.
* **bootstrap:** only when prices_monthly is empty: ingest the pinned file, then backfill 2021-01 to 2026-09. Otherwise do nothing.
* **Lock:** `run`, `backfill` and `bootstrap` hold one PostgreSQL advisory lock. A second one exits with a clear message.
* **Schedule:** supercronic, every day at 06:00 Africa/Nairobi, runs `run --scheduled`. Daily because WFP publishes irregularly; most days it finds nothing and logs `waiting`.
* **Pipeline container start:** migrate, bootstrap, then supercronic. **API container start:** migrate, then serve. The migration runner takes its own lock, so both can start together.

## I. Tests to have

| Test | Proves |
| :-- | :-- |
| Golden numbers | Every row of the table in contract 1, from the pinned file |
| Pinned data | Checksum matches; a changed file is refused |
| Cleaning | Small made-up rows: HDX tag row, wrong unit, retail row, `Maize (white)`, zero price, 90 KG conversion, linked market, overlap mean |
| Calendar lags | A gap month gives a missing lag, not the previous row |
| Gate | All eight combinations of missing lags |
| Ranking | Ties broken by market_id; negative rule scores keep their order after clipping; fewer than 5 markets |
| No leakage | Changing any price after M changes nothing stored for M |
| Outcome timing | Frozen history: no outcome at M = t+2, an outcome at M = t+3, null when no later price, null filled by a late price, 0 or 1 never changed |
| Safe re-runs | Each command twice: all tables except pipeline_runs are identical |
| Training guard | No live set before training end + 3 |
| Promotion | One active version at all times; rollback works |
| Schedule logic | Nothing new gives `waiting`; two new months are processed in order; a failed evaluate is retried |
| Handoff | Good files pass; each broken rule fails |
