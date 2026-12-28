# Contract 3: model interface and commands

## Who does what

Streams 2 and 3 supply **pure functions**: tables in, tables out, no database. Stream 1 owns the commands and all database reading and writing, and calls those functions. Nobody else needs database code.

Each of the two streams exposes its functions in one file, `stream_2/contract_api.py` and `stream_3/contract_api.py`, using the exact names below. If a stream's own code uses other names, that file is a thin wrapper.

Tables are pandas DataFrames. Column names and types follow contract 4.

## Stream 2 functions

| Function | Takes | Returns |
| :-- | :-- | :-- |
| `build_features` | prices, markets | One row per market-month in prices: market_id, month, then the nine features |
| `label_market_months` | prices | market_id, month, label (null when no future price) |
| `rule_predict` | features | market_id, month, score (= chg_3m, unclipped). Rows without chg_3m are left out |
| `evaluate` | predictions, outcomes, window_label | window_label, metric, value: one row per metric |

`evaluate` input: predictions has market_id, month, score, rank, k, source; outcomes has market_id, month, label for **all** reporting markets, including unscored ones. Null labels are left out of every count.

| Metric | Definition (pooled over the window, not averaged by month) |
| :-- | :-- |
| precision_at_k | Alerts that spiked / alerts with a 0 or 1 label |
| recall_at_k | Alerts that spiked / all spikes among reporting markets, including unscored ones |
| pr_auc | Average precision over scored rows; null if there are no positives |
| brier | Mean squared error over scored rows; null for `rule-v1`, whose score is not on a probability scale |
| base_rate | Positives / labelled reporting market-months |
| n_alerts, n_positive, n_months | Labelled alerts, positives among reporting markets, months in the window |
| n_months_cap_binds | Months with more than 5 markets reporting |

Stream 1 adds `lift_over_rule` (model precision_at_k minus the rule's, same window).

## Stream 3 functions

| Function | Takes | Returns |
| :-- | :-- | :-- |
| `apply_gate` | features | market_id, month, route (`model`, `rule`, `unscored`), reason (null unless unscored) |
| `model_predict` | features, artifact_path | market_id, month, score (0 to 1) |
| `top_k_alerts` | scored rows (market_id, month, score, source), markets_reporting | The same rows plus rank and is_alert |
| `train_model` | features with label, artifact_path | Saves the artifact; returns a dictionary: model, params, n_rows, n_positive, best_iteration |

`train_model` makes its own time-ordered validation split, uses early stopping and a fixed random seed of 42, and saves native XGBoost JSON.

## Window labels

| Kind | Format | Made by |
| :-- | :-- | :-- |
| Rolling matured | `matured_12m_to_2026-06`, `matured_6m_to_2026-06` | the `evaluate` command |
| Expanding-window test | `wf_2024-07_2024-12` | Stream 2 offline, loaded with `import-evaluation --path --xgb-version` |
| Seasonal split of either | suffix `_febmar` or `_rest` | same as its parent |

## Commands

Run as `python -m stream_1.pipeline <command>`. Every monthly command takes `--month YYYY-MM`.

| Command | Does |
| :-- | :-- |
| ingest, outcomes, score, evaluate, train | The five agreed steps |
| run `--month` or `run --scheduled` | ingest, outcomes, score, evaluate in order |
| backfill `--from --to` | Replays outcomes, score and evaluate month by month |
| promote `--model-version-id` | Promotes or rolls back |
| import-model, import-evaluation | Loads work done offline (Colab) |
| migrate, bootstrap, export-samples, export-openapi, validate-handoff | Setup and checks |

## Training window and leakage

* `train --month M` uses rows with month <= M-3, so every label window is complete by M.
* `training_window` stores the first and last training month.
* The `score` command writes a live set only for months at or after the training end + 3. Earlier months get the baseline set only.

## Model versions

* Artifact: `/models/<model_version_id>.json` on the `models` volume.
* `model_version_id` = `xgb-<M>-<first 8 characters of a hash of data_checksum and git_sha>`. Training twice on the same data and code gives the same ID and is skipped.
* Training always registers a `candidate`. Only `promote` changes that.
