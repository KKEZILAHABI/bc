# Contract 4: handoff files

Parquet, used while building. In operation the same columns are rows in PostgreSQL. `validate-handoff --kind <kind> --path <file>` checks a file against this page.

| Kind | Columns in order |
| :-- | :-- |
| prices | market_id int64, month string, price_kes_per_kg float64 |
| markets | market_id int64, name string, latitude float64, longitude float64 |
| features | market_id int64, month string, chg_1m, chg_3m, chg_6m float64 (null allowed), month_of_year int64, latitude, longitude float64, miss_chg_1m, miss_chg_3m, miss_chg_6m int64, label float64 (0, 1 or null) |
| predictions | model_version_id string, market_id int64, month string, score float64, rank int64, source string |
| evaluation_results | model_version_id string, window_label string, metric string, value float64 (null allowed) |

Extra checks: no duplicate keys; month matches `YYYY-MM`; score between 0 and 1; month_of_year 1 to 12 and equal to the month; each miss flag agrees with its lag; source is `model` or `rule`.

In an offline evaluation_results file, model_version_id is either `rule-v1` or the word `xgboost`. On import, `--xgb-version` says which registered version the `xgboost` rows belong to.

## Committed samples

`contracts/samples/` holds `prices.parquet`, `markets.parquet` and `features.parquet`, produced by `export-samples` from the pinned CSV. Stream 2 starts from the first two. Stream 3 can use the third until Stream 2 publishes its own.
