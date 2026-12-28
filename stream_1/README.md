# Stream 1: data, database, pipeline, API and scheduler

Owner: Jilton. Stream 1 owns the price data and its cleaning, the PostgreSQL tables, the monthly pipeline and its schedule, the API, and the repo itself: `contracts/`, Docker, CI and the root `README.md`. It calls the functions of Streams 2 and 3 and does all their database work.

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

Setup, ports and the mock are in the root `README.md`. Decisions and the development log are in `K_IMP.md`.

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

## Environment variables

Set them in `.env`, copied from `.env.example`. Containers read it only when they are created, so run `docker compose up -d --force-recreate api pipeline` after a change.

| Variable | Default | Meaning |
| :-- | :-- | :-- |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | maize, change-me, maize | The database account. Used only when the database volume is first created |
| `DB_PORT`, `API_PORT`, `WEB_PORT`, `MOCK_PORT` | 5440, 8000, 5180, 4010 | Ports on your computer. Container ports never change |
| `DATABASE_URL` | database `maize` on `db:5432` | The main database, as seen from the containers |
| `TEST_DATABASE_URL` | database `maize_test` on `db:5432` | Used only by the tests |
| `DATA_SOURCE` | `hdx` | `hdx` or `pinned`: where `ingest` and `run` read prices |
| `STREAM2_IMPL`, `STREAM3_IMPL` | `stub` | `stub` or `real` |
| `ADMIN_API_KEY` | empty | Key of the admin calls. Empty disables them. Never commit it |
| `CORS_ORIGINS` | http://localhost:5180 | Browser origins that may call the API, separated by commas |
| `TZ` | Africa/Nairobi | Time zone of the containers |
| `GIT_SHA` | dev | Not in `.env.example`. Stored with each model version and part of its ID. Build with it before a real training: `GIT_SHA=$(git rev-parse --short HEAD) docker compose build` |

## How a month is processed

`run` does these steps for month M and stops at the first failure. Each step is one transaction and one row in `pipeline_runs`.

1. **ingest:** read the CSV, clean it and add new market-months. A stored price is never changed.
2. **outcomes:** judge the rows of M-3 and earlier: did the price rise by 15% or more within three months?
3. **score:** build features from prices up to M. Store the ranked `rule-v1` set and, if a model is active, its set.
4. **evaluate:** compute the metrics of the last 12 and 6 matured months, and the data health of M.

Running a month again changes nothing except the log.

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

## Updating the pinned file

The tests, `bootstrap` and `ingest --source pinned` use `data/raw/`. The golden numbers in contract 1 belong to this exact file, so a new file is a contract change (see `contracts/README.md`).

1. Replace the CSV files in `stream_1/data/raw/`.
2. Write the new checksums: `cd stream_1/data/raw && sha256sum wfp_food_prices_ken.csv wfp_markets_ken.csv > CHECKSUMS.sha256`. Check them with `sha256sum -c CHECKSUMS.sha256`.
3. Update the date in `SOURCE.md`. If the last month changes, also update `PINNED_LAST_MONTH` in `ingest/sources.py` and `BOOTSTRAP_TO` in `pipeline/run.py`.
4. Regenerate the samples with `export-samples`, then run the tests. Golden numbers that differ are agreed in the contract change first, never edited just to pass.

## Tests

```bash
docker compose run --rm api ruff check .
docker compose run --rm api pytest
docker compose run --rm api pytest stream_1/tests/test_stubs.py
```

Tests create `maize_test` (from `TEST_DATABASE_URL`) if needed and rebuild its tables from the migrations. They refuse to run if it is the same database as `DATABASE_URL`. Do not run two test runs at once: they share this database. Tests never use the internet, and set their own admin key. CI (`.github/workflows/ci.yml`) runs the same checks on every push and pull request.

## Troubleshooting

| Problem | What to do |
| :-- | :-- |
| `port is already allocated` or `address already in use` | Another program uses the port. Change `DB_PORT`, `API_PORT`, `WEB_PORT` or `MOCK_PORT` in `.env`, then `docker compose up -d` |
| `checksum mismatch for wfp_food_prices_ken.csv` | The pinned file was changed. Restore it with `git checkout -- stream_1/data/raw`, or follow "Updating the pinned file" |
| Status `waiting` | Not an error: WFP has not published that month yet. The daily run tries again |
| A step has status `failed` | Read `error` in http://localhost:8000/api/v1/pipeline-runs, or `docker compose logs pipeline`. The next scheduled run tries the month again |
| Admin calls return 503 `admin_disabled` | Set `ADMIN_API_KEY` in `.env`, then `docker compose up -d --force-recreate api` |
| `password authentication failed` after changing `.env` | The database volume keeps the first password. Change it back, or reset |
| The mock fails with `network ... not found` | It was left over from a `down` without its profile. Run `docker compose --profile mock up -d --force-recreate mock` |
| Start again from nothing | `docker compose --profile mock down -v`, then `docker compose up -d`. This deletes the whole database, including imported models and metrics. Bootstrap takes about a minute |
