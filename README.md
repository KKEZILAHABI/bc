# Maize price spike early warning

Maize is Kenya's staple food, and a sudden price rise hurts poor households first.
This system reads the monthly wholesale maize prices that WFP publishes for Kenyan markets.
Each month it ranks the markets most at risk of a spike: a rise of 15% or more within the next three months.
It is for food security analysts who must decide which markets to look at first.
It also shows how its past alerts turned out. Built by Group 13.

## How it works

```text
WFP prices on HDX (monthly CSV)
      |
      v
  ingest ---> outcomes ---> score ---> evaluate      pipeline: daily at 06:00, or by hand
  clean and   judge past    rank the   precision,
  store       alerts        markets    recall ...
      |           |            |           |
      +-----------+-----+------+-----------+
                        v
                   PostgreSQL
                        |
                        v
                 API (FastAPI) ---> dashboard

Stream 2 supplies the features, label, rule and metrics.
Stream 3 supplies the model, the gate and the ranking.
```

## Streams

| Folder | Holds | Owner |
| :-- | :-- | :-- |
| `stream_1/` | Data, database, pipeline commands, API, scheduler | Jilton |
| `stream_2/` | Features, label, rule, evaluation | Nehemiah |
| `stream_3/` | XGBoost, gate, top-K, training | Dan |
| `stream_4/` | Dashboard | Jack |
| `contracts/` | The agreements between the streams | Jilton |

Streams 2, 3 and 4 are not merged yet. Until then Stream 1 uses stand-ins ("stubs") for Streams 2 and 3; see `stream_1/README.md`.

## Quick start

You need Docker with Compose.

```bash
cp .env.example .env
docker compose up --build
```

Then open the API docs at http://localhost:8000/docs. On the first start the pipeline loads the stored price file and replays 2021-01 to 2026-09, which takes about a minute. Until then the lists are empty.

Every pipeline command is described in `stream_1/README.md`. For example, to process one month by hand:

```bash
docker compose run --rm api python -m stream_1.pipeline run --month 2026-09
```

## Ports

| Service | Host port | Set in `.env` |
| :-- | :-- | :-- |
| db | 5440 | `DB_PORT` |
| api | 8000 | `API_PORT` |
| web (profile `web`, needs Stream 4) | 5180 | `WEB_PORT` |
| mock (profile `mock`) | 4010 | `MOCK_PORT` |

## Mock API

```bash
docker compose --profile mock up -d mock
```

It serves the examples in `contracts/openapi.json` at http://localhost:4010/api/v1, for example http://localhost:4010/api/v1/alerts. Stop it with `docker compose --profile mock stop mock`.

## Tests

```bash
docker compose run --rm api ruff check .
docker compose run --rm api pytest
```

The three mock tests are skipped unless the mock is running. CI runs the same checks on every push and pull request.

## Branches

* Branch from `dev`: `s1/...` to `s4/...`, by stream. Merge back to `dev` with a merge commit.
* Merge order: Stream 1, 2, 3, 4. Each merge must leave `docker compose up` working.
* `main` is the demo branch. Nobody commits to it directly.
* Change only your own folder. Secrets stay in `.env`, which is never committed.

## Contracts

`contracts/` holds the agreements on data, tables, functions, files, the API and the repo. Start with `contracts/README.md`, which also has the rule for changing them.

## Data

World Food Programme (WFP) food prices for Kenya, from the Humanitarian Data Exchange (HDX), dataset `wfp-food-prices-for-kenya`, licence CC BY-IGO. A copy is stored in `stream_1/data/raw/`; see `SOURCE.md` there.

## Honest limits

* The risk score is **not** a probability. Use it only to compare markets.
* The model is **under evaluation**. It has not been shown to beat the simple rule, which ranks markets by their price change over the last three months.
* The data is thin: 20 markets, usually about 5 reporting in a month, and 313 spikes in 20 years. When 5 or fewer markets report, every scored market becomes an alert.
* Markets without enough recent prices cannot be scored. They are listed as "not scored", which does not mean "no spike".
* Alerts marked `replayed` were computed afterwards from old data. They were not live warnings.
