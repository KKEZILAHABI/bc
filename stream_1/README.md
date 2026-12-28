# Stream 1: data, database, pipeline, API and scheduler

Owner: Jilton. The database tables, the API contract, all pipeline commands and all routes of the API are built.

| Path | Holds |
| :-- | :-- |
| `common/` | Settings, database connection, month arithmetic, handoff validation |
| `db/migrations/` | Numbered SQL files and the runner |
| `ingest/` | Reading, cleaning, HDX download |
| `adapters/` | Picks the stub or the real Stream 2 and Stream 3 functions |
| `stubs/` | Stand-ins for Streams 2 and 3 |
| `pipeline/` | The command line and one module per command |
| `api/` | The FastAPI app. The GET routes read the database (`queries.py`); the two admin routes retrain and promote (`admin.py`) |
| `data/raw/` | Pinned CSVs, their checksums and source |
| `tests/` | All tests |

Setup, ports and the test commands are in the root `README.md`. Environment variables are listed in `.env.example`. Decisions and the development log are in `K_IMP.md`.

## Commands

| Command | What it does | Example |
| :-- | :-- | :-- |
| `migrate` | Applies new migrations. Safe to repeat. The api and pipeline containers run it when they start | `docker compose run --rm api python -m stream_1.pipeline migrate` |
| `export-openapi` | Writes `contracts/openapi.json` from the API. Run it after any change to a route or model; a test fails if the file differs | `docker compose run --rm api python -m stream_1.pipeline export-openapi` |
| `ingest --month M [--source pinned\|hdx]` | Loads new prices for months up to M, and prints what was kept, dropped and added. The source defaults to `DATA_SOURCE`. Stored prices are never changed. Safe to repeat | `docker compose run --rm api python -m stream_1.pipeline ingest --month 2026-09 --source pinned` |
| `export-samples` | Writes `prices`, `markets` and `features` (with label) to `contracts/samples/` from the pinned CSV. Run it if the pinned file changes; a test fails if the samples differ | `docker compose run --rm api python -m stream_1.pipeline export-samples` |
| `validate-handoff --kind K --path FILE` | Checks a Parquet file against contract 4 and lists every broken rule (exit code 1). Kinds: `prices`, `markets`, `features`, `predictions`, `evaluation_results` | `docker compose run --rm api python -m stream_1.pipeline validate-handoff --kind features --path contracts/samples/features.parquet` |
| `outcomes --month M` | Judges every market-month up to M-3 that has no 0 or 1 yet, using prices up to M | `docker compose run --rm api python -m stream_1.pipeline outcomes --month 2026-09` |
| `score --month M` | Stores the `rule-v1` set and, from training end + 3, the set of the active version. A stored set is never changed. Stub versions need `STREAM3_IMPL=stub`, all others `real` | `docker compose run --rm api python -m stream_1.pipeline score --month 2026-09` |
| `evaluate --month M` | Metrics for the 12 and 6 months ending at M-3, whole and as `_febmar` and `_rest`, and the data health of M | `docker compose run --rm api python -m stream_1.pipeline evaluate --month 2026-09` |
| `train --month M` | Trains on months up to M-3, writes `/models/<id>.json` and registers a candidate | `docker compose run --rm api python -m stream_1.pipeline train --month 2025-03` |
| `promote --model-version-id ID` | Prints the newest 12 month metrics of both versions, then makes ID active. Also rolls back | `docker compose run --rm api python -m stream_1.pipeline promote --model-version-id rule-v1` |
| `import-model --path F --training-window A..B --params-path P` | Registers a native XGBoost JSON model trained offline, with a JSON object of parameters | `docker compose run --rm api python -m stream_1.pipeline import-model --path model.json --training-window 2006-01..2024-12 --params-path params.json` |
| `import-evaluation --path F [--xgb-version ID]` | Loads an evaluation_results Parquet file. `--xgb-version` is needed if it has `xgboost` rows | `docker compose run --rm api python -m stream_1.pipeline import-evaluation --path results.parquet --xgb-version ID` |
| `run --month M` | ingest, outcomes, score, evaluate. Stops at the first failure (exit code 1), or after ingest if M is `waiting` (exit code 0) | `docker compose run --rm api python -m stream_1.pipeline run --month 2026-09` |
| `run --scheduled` | Ingests everything new, then processes every stored month after the last successful `evaluate` | `docker compose run --rm api python -m stream_1.pipeline run --scheduled` |
| `backfill --from A --to B` | Replays outcomes, score and evaluate for each stored month, marked as `backfill` | `docker compose run --rm api python -m stream_1.pipeline backfill --from 2025-03 --to 2026-09` |
| `bootstrap` | Only if no price is stored: ingests the pinned file and backfills 2021-01 to 2026-09 | `docker compose run --rm api python -m stream_1.pipeline bootstrap` |

`outcomes`, `score`, `evaluate` and `train` end as `skipped` if month M has no stored price. `run`, `backfill` and `bootstrap` share one lock: a second one stops with a message and exit code 1.

`ingest` ends as `success` (rows added), `skipped` (nothing new), `waiting` (M is not in the file yet; not an error) or `failed` (exit code 1, reason in `pipeline_runs.error`).

## Admin calls

Both need the header `X-Admin-Key` with the value of `ADMIN_API_KEY` from `.env`. If that is empty, they return 503 `admin_disabled`. After changing it, run `docker compose up -d --force-recreate api`.

| Call | What it does |
| :-- | :-- |
| `POST /api/v1/admin/retrain`, optional body `{"month": "2026-09"}` | Runs `train` in the background of the API container and returns 202 at once. Follow it in `GET /api/v1/pipeline-runs`. 409 if a training run started less than 30 minutes ago and is still running |
| `POST /api/v1/admin/promote/{model_version_id}` | Runs `promote`. Also rolls back |

## Schedule

The pipeline container runs `migrate`, `bootstrap`, then supercronic with `pipeline/crontab`: `run --scheduled` every day at 06:00 Nairobi time. Most days it finds nothing and logs `waiting`. The ingest row of a scheduled run carries the month after the newest stored one. Read the log with `docker compose logs pipeline`.

## Stubs and real functions

`STREAM2_IMPL` and `STREAM3_IMPL` are `stub` (default) or `real`. Code gets the functions from `stream_1.adapters` (`stream2()` and `stream3()`), never from a stub directly. With `real`, a missing `stream_2/contract_api.py` or `stream_3/contract_api.py`, or a missing function in it, is an error; there is no fallback. `model_predict` and `train_model` in the Stream 3 stub are fake: never present their output as results.

## Adding a migration

1. Add the next numbered file to `db/migrations/`, for example `0002_short_name.sql`. Never edit a file that is already merged. Leave out `BEGIN` and `COMMIT`: the runner puts each file in its own transaction.
2. Regenerate the copy in `contracts/`: `docker compose run --rm api python -m stream_1.db.migrations.schema_copy`. A test fails if it differs.

## Test database

Tests create `maize_test` (from `TEST_DATABASE_URL`) if needed and rebuild its tables from the migrations. They refuse to run if it is the same database as `DATABASE_URL`. Do not run two test runs at once: they share this database.
