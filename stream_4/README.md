# Stream 4: dashboard

Owner: Jack (@jackton-otieno). React + Vite + TypeScript, served by nginx in Docker.

For a county food security officer: which wholesale maize markets to follow up this month,
how past alerts turned out, and how healthy the data and pipeline are. It reads the
Stream 1 API (`/api/v1`, contract 5) and nothing else.

## Screens

| Tab | Endpoints | Shows |
| :-- | :-- | :-- |
| Status bar | `/health`, `/alerts` | month shown, markets reporting, alerts shown ("3 of 4", i.e. of K), not scored, and a model badge ("Rule only" while `rule-v1` is active, "Under evaluation" once a trained model is) |
| This month | `/alerts?month=`, `/alerts?model_version_id=rule-v1`, `/markets` | previous/next month buttons; ranked alert cards (risk score, model or rule, price); a map of Kenya with alerts numbered by rank and not-scored markets as rings; not-scored markets with reason; optional side-by-side rule list; stub and replayed warnings |
| Past alerts | `/accuracy?window=` | spike, no spike, pending, no data to judge, per alert and in total |
| Evaluation | `/evaluation`, `/model-versions`, `/health` | a one-line summary, then the pipeline's metrics in plain words with a short explanation each; all model versions; system details (latest data month, active version, database) |
| Markets | `/markets`, `/markets/{id}/prices`, `/accuracy?window=12` | price history (last 3 years by default, or all years) with red dashed lines at months the market was alerted; months reported |
| Data health | `/data-health`, `/pipeline-runs` | reporting, rule fallback and not scored per month (last 3 years by default); recent pipeline runs |

The layout works on phones: tables scroll sideways, the map moves under the alert cards, and the tabs scroll. The map outline of Kenya is approximate; it is for placing markets, not measuring distance.

The dashboard never computes a metric. The only arithmetic is "x of y judged alerts spiked" on Past alerts, from the counts the API returns, and turning metric values into percentages on Evaluation.

## Agreed wording (contract 5)

* The number is a **risk score**, never a probability.
* A trained model is labelled **under evaluation**. While `rule-v1` is active the page says **"Rule only"** and that no trained model is active.
* A rule score of 0.00 is explained on the page: the price did not rise (scores are cut off at 0).
* A not-scored market is never shown as "no spike".
* `is_stub: true` shows a red "stub output" warning; `replayed: true` says the list was computed afterwards.

## Run it

Needs Node 22.19 or newer (the test tools refuse older versions). No suitable Node? Run the tests in Docker instead:

```bash
cd stream_4
docker run --rm -v "${PWD}:/app" -v /app/node_modules -w /app node:22 sh -c "npm ci && npm test"
```


```bash
cd stream_4
npm ci
npm run dev        # http://localhost:5173, forwards /api to the API on http://localhost:8000
npm run dev:mock   # same, but forwards /api to the Prism mock on http://localhost:4010
npm test           # 30 tests, run against the examples in contracts/openapi.json
npm run build      # type check + production build
```

Start the API with `docker compose up` from the repo root, or the mock with
`docker compose --profile mock up -d mock`.

In Docker, from the repo root:

```bash
docker compose --profile web up --build
```

The `web` service builds this folder and serves it on http://localhost:5180 (`WEB_PORT`).
nginx listens on 5173 inside the container and forwards `/api` to `api:8000`.

## Keeping to the contract

* `src/api/schema.ts` (types) and `src/test/contract-examples.json` (example responses) are
  **generated** from `contracts/openapi.json`. Never edit them by hand.
* After a `contract-change` pull request, run `npm run gen:contract` and commit the result.
* `npm run check:contract` fails if they are out of date. It should run in CI (see below).
* `src/lib/checks.ts` checks every `/alerts` response at run time: K = min(5, reporting),
  counts match the lists, ranks run 1..n, scores lie in 0..1 and never rise down the list,
  and ties inside 0..1 are in market_id order (ties at 0 or 1 can be in any order, because
  ranking uses the unclipped score). Any break shows a red banner on This month.

## CI (for Jilton to add to `.github/workflows/ci.yml`)

```yaml
  stream-4:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: stream_4
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-node@v4
        with:
          node-version: 22
          cache: npm
          cache-dependency-path: stream_4/package-lock.json
      - run: npm ci
      - run: npm run check:contract
      - run: npm test
      - run: npm run build
```

## Folder

```
stream_4/
  Dockerfile, nginx.conf      the web service
  scripts/gen-contract.mjs    makes the two generated files from contracts/openapi.json
  src/api/                    schema.ts (generated), types.ts, client.ts
  src/lib/checks.ts           run-time contract checks
  src/pages/                  one file per tab, with its tests
  src/test/                   test setup and the contract examples (generated)
```
