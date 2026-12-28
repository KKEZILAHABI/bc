# Maize price spike early warning

Group 13. The system reads monthly WFP wholesale maize prices for Kenyan markets and ranks the markets most at risk of a price spike in the next 3 months. The project is being built; this is a first version of the README.

## Folders

| Path | Holds | Owner |
| :-- | :-- | :-- |
| `stream_1/` | Data, database, pipeline commands, API, scheduler | Jilton |
| `stream_2/` | Features, label, rule, evaluation | Nehemiah |
| `stream_3/` | XGBoost, gate, top-K, training | Dan |
| `stream_4/` | Dashboard | Jack |
| `contracts/` | The agreements between the streams; start with `contracts/README.md` | Jilton |

## Quick start

```bash
cp .env.example .env
docker compose up --build
```

Then open http://localhost:8000/docs.

| Service | Host port | Set in `.env` |
| :-- | :-- | :-- |
| db | 5440 | `DB_PORT` |
| api | 8000 | `API_PORT` |
| web (profile `web`) | 5180 | `WEB_PORT` |
| mock (profile `mock`) | 4010 | `MOCK_PORT` |

The `web` service needs Stream 4, which does not exist yet.

## Mock API

```bash
docker compose --profile mock up -d mock
```

It serves the examples in `contracts/openapi.json` at http://localhost:4010/api/v1, for example http://localhost:4010/api/v1/alerts.

## Tests

```bash
docker compose run --rm api ruff check .
docker compose run --rm api pytest
```

The three mock tests are skipped unless the mock is running.

## Branches

Branch from `dev` (`s1/...` to `s4/...`) and merge back to `dev`. `main` is the demo branch; nobody commits to it directly.

## Data

World Food Programme (WFP) food prices for Kenya, from the Humanitarian Data Exchange (HDX), licence CC BY-IGO. See `stream_1/data/raw/SOURCE.md`.

## Earlier notes

Initial Repo
