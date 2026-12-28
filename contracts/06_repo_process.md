# Contract 6: repo and process

## Layout and owners

| Path | Owner | GitHub handle |
| :-- | :-- | :-- |
| `stream_1/` data, database, pipeline commands, API, scheduler | Jilton | KKEZILAHABI |
| `stream_2/` features, label, rule, evaluation | Nehemiah | nehxmiah |
| `stream_3/` XGBoost, gate, top-K, training | Dan | danmwix |
| `stream_4/` dashboard | Jack | jackton-otieno |
| `contracts/`, `.github/`, `docker-compose.yml`, `Dockerfile`, `requirements.txt`, root `README.md` | Jilton | same as stream_1 |

Folder names use the underscore form, so `stream3/` becomes `stream_3/`.

## Docker

| Service | Image | Host port | Container port | Notes |
| :-- | :-- | :-- | :-- | :-- |
| db | postgres:16 | 5440 | 5432 | Volume `pgdata` |
| api | root `Dockerfile` | 8000 | 8000 | Volume `models` |
| pipeline | root `Dockerfile` | none | none | Volume `models`; runs supercronic |
| web | `stream_4/Dockerfile` | 5180 | 5173 | In profile `web` until Stream 4 is merged |
| mock | stoplight/prism:5.14.3 | 4010 | 4010 | In profile `mock`; development only |

Host ports come from `.env` (`DB_PORT`, `API_PORT`, `WEB_PORT`, `MOCK_PORT`), with the defaults above. Containers talk to each other on container ports, so the api and pipeline always reach the database at `db:5432`. The Compose project name is `maize`, and no service sets a fixed container name, so nothing clashes with other projects.

Streams 2 and 3 are libraries used by the pipeline service, so they need no container of their own.

## Versions

Python 3.12. One root `requirements.txt` for all Python code:

fastapi 0.169.1, uvicorn 0.58.0, pydantic 2.14.4, pydantic-settings 2.16.4, psycopg[binary] 3.3.11, httpx 0.29.0, pandas 2.3.3, pyarrow 27.0.0, numpy 2.5.5, scikit-learn 1.10.0, xgboost-cpu 3.5.0, pytest 9.2.0, schemathesis 4.36.5, ruff 0.17.8.

`xgboost-cpu` is the same library without the large GPU download; the import name is still `xgboost`.

## Process

* `main` is the demo branch, `dev` is where work is merged. Nobody commits directly to `main`.
* Feature branches start from `dev`: `s1/...`, `s2/...`, `s3/...`, `s4/...`.
* Random seed 42 everywhere. Secrets only in `.env`, which is never committed.
* Merge order: Stream 1, Stream 2, Stream 3, Stream 4. Each merge must leave `docker compose up` working.
