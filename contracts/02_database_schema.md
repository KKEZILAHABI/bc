# Contract 2: database schema

PostgreSQL 16. Plain numbered SQL migrations in `stream_1/db/migrations/`, owned by Stream 1. `contracts/schema.sql` is a generated copy of all migrations joined in order; a test fails if they differ.

General rules: months are text with a `YYYY-MM` check; timestamps are `timestamptz`; prices, scores and metric values are double precision; no table is ever truncated by a command.

## Tables

**markets**: market_id integer (key), name text, latitude, longitude. All required.

**prices_monthly**: market_id (to markets), month, price_kes_per_kg (above 0), loaded_at (default now). Key: market_id and month. Rows are inserted once and never updated.

**pipeline_runs**: one row per step, not per whole run.

| Column | Rule |
| :-- | :-- |
| pipeline_run_id | generated big integer, key |
| month | required |
| step | ingest, outcomes, score, evaluate, train |
| trigger | manual, scheduled, backfill, api |
| started_at, finished_at | finished_at is null while running |
| status | running, success, waiting, skipped, failed |
| error | text, null |
| data_checksum | text, null |

**model_versions**

| Column | Rule |
| :-- | :-- |
| model_version_id | text, key |
| created_at | default now |
| model | `xgboost`, `rule_3m` or `stub` |
| params_json | jsonb, required |
| training_window | text `YYYY-MM..YYYY-MM`, null for the rule |
| data_checksum, git_sha, artifact_path | text, null |
| status | candidate, active, retired. A partial unique index allows only one active row |

The first migration seeds `rule-v1` (model `rule_3m`, empty params, status active).

**predictions**: model_version_id, pipeline_run_id (the score step), market_id, month, score (0 to 1), rank (1 or more), source (`model` or `rule`). Key: model_version_id, market_id, month. Never updated or deleted. A second unique rule covers model_version_id, month, rank.

**unscored_markets**: model_version_id, pipeline_run_id, market_id, month, reason (`no_price_3_months_ago` or `no_price_history`). Key: model_version_id, market_id, month. Never updated or deleted.

**outcomes**: market_id, month (together the key, and a link to prices_monthly), label (0, 1 or null), resolved_at. Null means "no data to judge". A null may later become 0 or 1 if a late price arrives. A 0 or 1 never changes.

**evaluation_results**: model_version_id, window_label, metric (together the key), value (null allowed when a metric cannot be computed).

**data_health**: month (key), markets_reporting, fallback_count, missing_lag_count, not_scored_count.

| Count | Definition, always from the gate and not from the active model |
| :-- | :-- |
| markets_reporting | Markets with a price that month |
| fallback_count | Markets the gate routes to `rule` |
| missing_lag_count | Markets with at least one missing lag |
| not_scored_count | Markets the gate routes to `unscored` |

**schema_migrations**: filename (key), applied_at.

## Derived values

* K for a month = min(5, rows in predictions + rows in unscored_markets for the shown set). It comes from stored rows, so a late price never changes an old alert list.
* **Shown set for a month:** the non-`rule-v1` set with the highest pipeline_run_id; if there is none, the `rule-v1` set.

## Safe re-runs

Running a command twice for the same month leaves every table unchanged except `pipeline_runs`, which is the audit log and gains rows.
