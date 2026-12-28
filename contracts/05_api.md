# Contract 5: API

FastAPI, base path `/api/v1`. Response models are written first in Pydantic; `openapi.json` is exported from them. snake_case JSON. Lists are always wrapped in an object. Missing values are explicit nulls. The API reads PostgreSQL only; it never loads a model and never computes a metric.

## Errors

Every error has the shape `error: { code, message }`.

| HTTP | Codes |
| :-- | :-- |
| 401 | unauthorized |
| 404 | market_not_found, month_not_scored, model_version_not_found, not_found (unknown URL) |
| 405 | method_not_allowed (wrong HTTP method) |
| 409 | already_active, train_in_progress |
| 422 | invalid_request |
| 500 | internal_error |
| 503 | database_unavailable, admin_disabled, not_implemented (scaffold only) |

Every route declares the error codes it can return, so the spec lists them. `internal_error` is declared on every route. `not_found` and `method_not_allowed` belong to no route, so the spec does not list them.

## Read endpoints

**GET /health**: status (`ok`), database (`ok`), latest_data_month (null if empty), active_model_version_id. Returns 503 if the database is down.

**GET /markets**: markets: [ market_id, name, latitude, longitude, first_month, last_month, months_reported ], sorted by name.

**GET /markets/{market_id}/prices**: market_id, name, unit (`KES/kg`), prices: [ month, price_kes_per_kg ]. Every calendar month between the first and last is present; a month without a price has null.

**GET /alerts?month=&model_version_id=**: both optional. Default month: the newest scored month. Default set: the shown set (contract 2). Pass `rule-v1` to get the baseline list for the comparison screen.

| Field | Meaning |
| :-- | :-- |
| month, is_latest | The month shown, and whether it is the newest scored month |
| latest_data_month | Newest month with prices |
| k, markets_reporting, alerts_shown, not_scored_count | For the status bar |
| model_version_id, model | Version and kind |
| is_stub | True if made by the Stream 3 stub. Must be false in the demo |
| replayed | True if made by a backfill, not live in that month |
| alerts | rank, market_id, market_name, latitude, longitude, price_kes_per_kg, score, source; rank 1 to K only |
| not_scored | market_id, market_name, reason |

**GET /accuracy?window=&model_version_id=**: window is 6 to 12, default 12. Covers the last `window` matured months plus every later month.

| Field | Meaning |
| :-- | :-- |
| window, first_month, last_matured_month, latest_month | The range covered |
| counts | alerts, spike, no_spike, pending, no_data |
| rows | month, rank, market_id, market_name, score, source, status, resolved_at, replayed; alerts only, newest month first |

Status: `spike`, `no_spike`, `pending` (the 3 months are not published yet), `no_data` (the 3 months passed and the market published no price).

**GET /evaluation?model_version_id=**: default is the active version. model_version_id, results: [ window_label, metric, value ].

**GET /data-health**: months: [ month, markets_reporting, k, fallback_count, fallback_rate, missing_lag_count, not_scored_count ], oldest first. fallback_rate = fallback_count / markets_reporting. k = min(5, markets_reporting).

**GET /model-versions**: model_versions: [ model_version_id, created_at, model, status, training_window, git_sha, metrics ], newest first. metrics: [ window_label, metric, value ] for the newest `matured_12m` window, or an empty list.

**GET /pipeline-runs?limit=**: limit 1 to 200, default 50. pipeline_runs: [ pipeline_run_id, month, step, trigger, status, started_at, finished_at, error ], newest first.

## Admin endpoints

Header `X-Admin-Key`, compared with `ADMIN_API_KEY` from `.env`. If the variable is empty, both return 503 `admin_disabled`.

**POST /admin/retrain**: optional body field month (default: newest data month). Returns 202 with pipeline_run_id, month, status. Trains in the background and registers a candidate. Returns 409 if a training run started less than 30 minutes ago and is still running.

**POST /admin/promote/{model_version_id}**: returns 200 with the model version. Also used to roll back.

## Notes

Clarifications confirmed by Jilton on 28 December 2026. They change no route, field or code, and `openapi.json` is the same.

* Retrain without a month on an empty database returns 422 `invalid_request`, because there is no newest data month.
* A malformed JSON body returns 422 `invalid_request` before the key is checked. Nothing runs.
* `not_implemented` stays in the spec as a reserved code. No route returns it.

## Mock for the dashboard

Every response model carries one realistic example, using real market names. Prism serves `openapi.json` on port 4010.

## Dashboard wording agreed

Call the number "risk score". Label the model "under evaluation". Never show an unscored market as "no spike".
