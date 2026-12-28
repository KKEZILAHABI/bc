# Stream 1: data, database, pipeline, API and scheduler

Owner: Jilton. This is a first version; the database tables, the API contract and the commands below are built; the other pipeline commands are not.

| Path | Holds |
| :-- | :-- |
| `common/` | Settings, database connection, month arithmetic, handoff validation |
| `db/migrations/` | Numbered SQL files and the runner |
| `ingest/` | Reading, cleaning, HDX download |
| `adapters/` | Picks the stub or the real Stream 2 and Stream 3 functions |
| `stubs/` | Stand-ins for Streams 2 and 3 |
| `pipeline/` | The command line and one module per command |
| `api/` | The FastAPI app. Only `/api/v1/health` works; the other routes return 503 `not_implemented` |
| `data/raw/` | Pinned CSVs, their checksums and source |
| `tests/` | All tests |

Setup, ports and the test commands are in the root `README.md`. Environment variables are listed in `.env.example`. Decisions and the development log are in `K_IMP.md`.

## Commands

| Command | What it does | Example |
| :-- | :-- | :-- |
| `migrate` | Applies new migrations. Safe to repeat. The api and pipeline containers run it when they start | `docker compose run --rm api python -m stream_1.pipeline migrate` |
| `export-openapi` | Writes `contracts/openapi.json` from the API. Run it after any change to a route or model; a test fails if the file differs | `docker compose run --rm api python -m stream_1.pipeline export-openapi` |
| `ingest --month M [--source pinned\|hdx]` | Loads new prices for months up to M, and prints what was kept, dropped and added. The source defaults to `DATA_SOURCE`. Stored prices are never changed. Safe to repeat | `docker compose run --rm api python -m stream_1.pipeline ingest --month 2026-09 --source pinned` |

`ingest` ends as `success` (rows added), `skipped` (nothing new), `waiting` (M is not in the file yet; not an error) or `failed` (exit code 1, reason in `pipeline_runs.error`).

## Adding a migration

1. Add the next numbered file to `db/migrations/`, for example `0002_short_name.sql`. Never edit a file that is already merged. Leave out `BEGIN` and `COMMIT`: the runner puts each file in its own transaction.
2. Regenerate the copy in `contracts/`: `docker compose run --rm api python -m stream_1.db.migrations.schema_copy`. A test fails if it differs.

## Test database

Tests create `maize_test` (from `TEST_DATABASE_URL`) if needed and rebuild its tables from the migrations. They refuse to run if it is the same database as `DATABASE_URL`. Do not run two test runs at once: they share this database.
