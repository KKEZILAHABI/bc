# Stream 1: data, database, pipeline, API and scheduler

Owner: Jilton. This is a first version; the pipeline commands and the database tables are not built yet.

| Path | Holds |
| :-- | :-- |
| `common/` | Settings, database connection, month arithmetic, handoff validation |
| `db/migrations/` | Numbered SQL files and the runner |
| `ingest/` | Reading, cleaning, HDX download |
| `adapters/` | Picks the stub or the real Stream 2 and Stream 3 functions |
| `stubs/` | Stand-ins for Streams 2 and 3 |
| `pipeline/` | The command line and one module per command |
| `api/` | The FastAPI app; only `/api/v1/health` for now |
| `data/raw/` | Pinned CSVs, their checksums and source |
| `tests/` | All tests |

Setup, ports and the test commands are in the root `README.md`. Environment variables are listed in `.env.example`. Decisions and the development log are in `K_IMP.md`.
