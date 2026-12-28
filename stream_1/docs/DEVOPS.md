# Docker, CI and README guide

Read with contract 6.

## A. Root Dockerfile (used by api and pipeline)

* Base `python:3.12-slim-bookworm`, plus system packages `libgomp1` (XGBoost needs it), `curl` and `tzdata`.
* Install the root `requirements.txt`, then copy the repo to `/app`. Build argument `GIT_SHA`, default `dev`.
* Supercronic v0.2.51 from the aptible/supercronic GitHub releases. Check the SHA-1 and fail the build on a mismatch:
  * amd64: `1692066e350a88ff4d7d6474fe3c7a6c41ec5e89`
  * arm64: `9d4c2000493215a1898502b2fc2dada3e8ea8c7a`
* Run as a non-root user with UID and GID 1000 (the usual WSL user), so files written into the mounted repo belong to you. `/models` is created with the same owner.
* Start-up scripts are set as the service `command`, not as an entrypoint, so `docker compose run --rm api pytest` runs only the tests.
* `.dockerignore`: git folder, `.env`, caches, virtual environments, `node_modules`, notebooks.

## B. docker-compose.yml

* Services, ports, volumes and profiles as in contract 6. Mount the repo at `/app` for development, so code changes need no rebuild.
* `db` has a health check; `api` and `pipeline` wait for it. `api` has a health check on `/api/v1/health`.
* `docker compose up` must work with no `stream_4` folder.

## C. .env.example

| Variable | Default |
| :-- | :-- |
| POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_DB | maize, change-me, maize |
| DB_PORT, API_PORT, WEB_PORT, MOCK_PORT | 5440, 8000, 5180, 4010 (host side only) |
| DATABASE_URL | points at `db:5432` with the values above, never at DB_PORT |
| TEST_DATABASE_URL | same server, database `maize_test` |
| DATA_SOURCE | hdx |
| STREAM2_IMPL, STREAM3_IMPL | stub, stub |
| ADMIN_API_KEY | empty (admin calls disabled) |
| CORS_ORIGINS | http://localhost:5180 |
| TZ | Africa/Nairobi |

## D. Tests

* Run in the container: `docker compose run --rm api pytest`. Tests create `maize_test` if needed and rebuild its tables from the migrations. They never touch the main database and refuse to run if both URLs are the same.
* API conformance: Schemathesis loads the app directly (no server), 25 examples per endpoint, with four checks: no server error, status code, content type and response schema. Admin endpoints are tested there without a key; ordinary tests cover them with a key.

## E. CI: `.github/workflows/ci.yml`

Runs on every push and pull request, on ubuntu-latest, with a PostgreSQL 16 service and Python 3.12.

| Plan check | How |
| :-- | :-- |
| Golden numbers, pinned data, safe re-runs, outcome timing | pytest |
| API conformance | Schemathesis in pytest, plus: export the spec and fail if it differs from `contracts/openapi.json` |
| Handoff files | `validate-handoff` on every file in `contracts/samples/` |
| One evaluation function | A test that model and rule go through the same `evaluate` |
| Style | ruff |

The dashboard job is added when Stream 4 is merged.

## F. README outlines

**Root `README.md`:** what the system does and for whom (5 lines); a text diagram of the flow; the four streams, owners and folders; quick start (copy `.env.example` to `.env`, start Docker Compose, open the API docs); ports; how to run the mock; how to run tests; branch and merge rules; where contracts are; data source and CC BY-IGO credit to WFP on HDX; honest limits (risk score is not a probability; the model is under evaluation; thin data).

**`stream_1/README.md`:** what Stream 1 owns; folder map; every command with one example; environment variables; how a month is processed; how to add a migration; how to update the pinned file; stubs and how to switch to real code; tests; troubleshooting (port in use, checksum mismatch, `waiting` status, reset with a clean volume).
