# K_IMP: decisions, stubs, tests, integration and next steps

Owner: Jilton (Stream 1). Written 28 December 2026. Every default in the implementation plan is accepted unless this file says otherwise.

**Status: nothing blocks development.** Section 9 lists what is still open; none of it is needed to build.

## 1. Decisions: open items in the plan, now closed

| Open item | Decision | Why |
| :-- | :-- | :-- |
| Stream owners | 1 Jilton, 2 Nehemiah, 3 Dan, 4 Jack | From the plan |
| Fallback gate | Threshold **0.34**: at most one of the three lags may be missing | Dan measured it. Against 0.20, unscored rows fall from 25.8% to 20.0% and rule rows from 20.9% to 2.4% (2021 onwards) |
| Calibration | Not built. The field is `score`; the dashboard says "risk score" | Not needed for a ranking, and saves time. Dan's reliability check is for the report only |
| Contract freeze and integration checklist | Jilton | Nobody else had it |
| Tests A2 and A5 | Out of scope | The plan names them first to cut |
| Retraining | Quarterly, by command | Automatic triggers are a stretch goal |
| Who signs off a promotion | Nehemiah. Dan trains, Nehemiah approves from the metrics, Jilton runs the command | The person who built the model should not approve it |
| Admin calls | Both built, protected by a key in `.env`. No admin screen | The screen is a stretch goal |
| Who presents | Jilton opens and runs the live demo; each person explains their own stream | Simplest fair split |

## 2. Decisions: gaps in the paper, now closed

| Gap | Decision |
| :-- | :-- |
| Meaning of "over 20% missing" | Share of the three lag features only, threshold 0.34 |
| No price 3 months back | Not ranked. Stored with a reason and shown in a "not scored" box |
| Label with missing future months | Maximum over the future months that exist; at least one is needed. This reproduces 1,209 and 313 (Dan's finding) |
| Which series | `Maize` (KG) and `Maize (white, dry)` (90 KG divided by 90), mean on overlap |
| Ties | Score, then market_id |
| Month encoding | Integer 1 to 12 |
| "Probability" | Never used |
| Rule as baseline and fallback | Every month stores two sets: the live set, and a pure rule set under `rule-v1`. Each row also stores its source |
| Which tests | A1, A3 with ablation, Precision@K (Nehemiah). A4 loss curves (Dan, while training) |

## 3. Decisions: things the plan did not cover

| # | Question | Decision |
| :-- | :-- | :-- |
| 1 | The plan has the system starting empty, so "predicted versus actual" would have nothing to show | Replay past months with `backfill`. Replayed rows are marked `replayed`, so nobody claims they were live |
| 2 | A model trained on all data would cheat in a replay | Demo model: `train --month 2025-03`, which learns from months up to 2024-12. Its replay covers 2025-03 to 2026-09. `score` refuses earlier months |
| 3 | The champion rule says promote only if better than the rule, but Dan finds neither beats the base rate | The **first** XGBoost version is promoted as "under evaluation", because comparing it with the rule is the project's question. From the second version on, the champion rule applies in full |
| 4 | Rule scores can be negative or above 1; the API promises 0 to 1 | Rank on the raw value, then clip for storage. The order is preserved |
| 5 | Who writes database code for score, evaluate and train | Stream 1. Streams 2 and 3 only supply functions |
| 6 | Outcome timing against the 1,209 count | Golden numbers label every row with any future price. Live outcomes wait until 3 months have passed |
| 7 | Alerts whose market never reports again | Status `no_data`, separate from `pending`, left out of all metrics |
| 8 | Recall when a spike was in an unscored market | It counts as missed. Outcomes are stored for all reporting markets |
| 9 | WFP revises an old price | Keep the first stored price and log the count, so old predictions stay reproducible |
| 10 | "Monthly schedule" with irregular updates | Check daily at 06:00 Nairobi time; act only when a new month appears |
| 11 | "Re-run leaves the database unchanged" against a run log | `pipeline_runs` is the log and is exempt |
| 12 | Should the API load the model | No. It only reads the database. Only `score` loads the model |
| 13 | How retrain works from the API | It runs in the background in the API container, which uses the same image |
| 14 | Mock server | Prism on port 4010, from `openapi.json` |
| 15 | Folder names | `stream_1` to `stream_4` |
| 16 | Demo data source | The live service uses HDX. First start and all tests use the pinned file |
| 17 | pandas version | 2.3.3 instead of 3.x, which changes text columns and could break Colab code |
| 18 | Host ports 5432 to 5435 and 5173 are used by other containers | Database on host port 5440, dashboard on 5180. All host ports can be changed in `.env`; container ports stay standard |

## 4. Differences from the plan (all small additions)

* Tables: `unscored_markets` (Jack's "not scored" box needs reasons) and `schema_migrations`.
* Columns: `trigger` in pipeline_runs, `not_scored_count` in data_health.
* Commands: backfill, promote, import-model, import-evaluation and setup commands.
* API: an optional `model_version_id` on alerts and accuracy.
* Freeze: the plan's date was 17 December. The contracts are tagged `v1.0` in prompt P3. Teammates can object with a reason until Stream 2 integration starts; otherwise it stands.
* Branches: `dev` plus feature branches, as you asked, instead of one branch per person.

## 5. Risks in the plan and how they are handled

| Risk | Handling |
| :-- | :-- |
| Few positive events | Every window stores n_positive, n_alerts and base_rate |
| Leakage | Features use prices up to M only; training guard; a test that changes future prices |
| Different labels in code and paper | One label function, tested on the golden numbers |
| Data file changes | CSV and checksum committed |
| Contract drift | Spec check in CI, handoff validation, change rule |
| Evaluation lag | `pending`, `no_data`, `spike`, `no_spike` are separate |
| Noisy accuracy | 6 and 12 month windows |
| No new WFP data | `waiting` status; old alerts never repeated |
| Silent model swap | Only `promote` changes the active model |

**A risk the plan missed.** When 5 or fewer markets report, every scored market becomes an alert, so ranking cannot change Precision@K. The cap binds in only 32 of 248 months. Overall Precision@K will therefore look almost the same for the model and the rule. We store `n_months_cap_binds`, and Nehemiah should report those 32 months separately, beside PR-AUC.

## 6. Stubs

| Stub | Real or fake | Replaced by |
| :-- | :-- | :-- |
| build_features, label_market_months, rule_predict | Complete and correct | Nehemiah |
| evaluate | Complete except pr_auc and brier, which are null | Nehemiah |
| apply_gate, top_k_alerts | Complete and correct | Dan |
| model_predict | **Fake scores** | Dan |
| train_model | **Fake artifact** | Dan |
| Dashboard | None; Jack uses the mock on port 4010 | Jack |

Switches: `STREAM2_IMPL` and `STREAM3_IMPL` in `.env`. Stub versions have IDs starting `stub-`, and the API returns `is_stub` as true. Never present stub scores as results.

## 7. How testing works without the others

* The stubs satisfy the same signatures as the real functions, so every command, table and endpoint runs from start to finish.
* Golden numbers use the pinned CSV and the complete label stub, so they already prove the data work.
* Outcome timing and safe re-runs use small made-up price histories.
* The API is checked against its own spec. Jack's screens are checked against the same spec through the mock.
* Not tested until integration: real model quality, real pr_auc and brier, and the dashboard.

## 8. Integration

Order: Stream 2, Stream 3, Stream 4. One at a time. Prompts I1 to I3 do the work.

| Step | Needed from them | Accepted when |
| :-- | :-- | :-- |
| I1 Stream 2 | `stream_2/` with `contract_api.py` | On the pinned data, their features, labels and rule scores equal the stub's exactly (1e-9); golden numbers pass; pr_auc and brier are filled |
| I2 Stream 3 | `stream_3/` with `contract_api.py` | Their gate and top-K equal the stub's; a model trains, is promoted, and is replayed from 2025-03; no stub rows remain |
| I3 Stream 4 | `stream_4/` with a Dockerfile serving container port 5173 (host 5180) | All five screens show real data; `docker compose up` starts all four services |

After I2, reset the database volume once, because it holds stub predictions.

**If a stream is late.** Stream 2: demo on its stubs, which are correct; only pr_auc and brier are missing. Stream 3: demo with `rule-v1` active, never with the fake model. Stream 4: demo from the API docs page.

## 9. Still open

| Item | Who decides | Effect if never settled |
| :-- | :-- | :-- |
| Official presentation date and slot | Lecturer | None on the build. We aim to be demo-ready on 29 December |
| GitHub handles for CODEOWNERS | Each member sends theirs | CODEOWNERS stays commented out |
| Approval of contracts v1.0 | Nehemiah, Dan and Jack | Stands by default (plan rule) |
| Sign-off of the first real model | Nehemiah, after I2 | The demo runs on the rule |
| Automatic retraining, admin screen, A2, A5, calibration | Not planned | Future work slide |

## 10. Messages to send

**All:** Contracts v1.0 are in `contracts/`. Branch from `dev` and change only your own folder. Object with a reason before integration, or they stand. Folders are `stream_1` to `stream_4`. Send me your GitHub handle.

**Nehemiah:** Your functions and signatures are in `contracts/03_model_interface.md`. Expose them in `stream_2/contract_api.py`; you need no database code. Start from `contracts/samples/`. Labels take the maximum over whichever of the next 3 months exist. Please report the 32 months with more than 5 markets separately. The ablation and expanding-window results are yours; send them as an evaluation_results Parquet file, with `rule-v1` or `xgboost` as the version.

**Dan:** Gate 0.34 is adopted. Rename `stream3` to `stream_3` and expose four functions in `stream_3/contract_api.py`. I do the database side of score and train. Keep the rule score unclipped; I clip after ranking. The demo model trains on months up to 2024-12.

**Jack:** Run the mock with the `mock` profile, port 4010, and generate types from `contracts/openapi.json`. Use `not_scored`, the `no_data` status and "risk score". For the rule list, call alerts with `model_version_id=rule-v1`. Metrics come from evaluation; accuracy returns counts only. Your app keeps port 5173 inside its container, but opens at http://localhost:5180. If you run Vite outside Docker on 5173, add http://localhost:5173 to `CORS_ORIGINS` in your own `.env`.

## 11. NEXT STEPS (starting point)

1. Do the setup in `PROMPTS.md`, then run P1 to P9 in order.
2. Push `dev` and the `v1.0` tag after P3, so Jack can start, and `dev` again after P5, which adds the sample files for Nehemiah and Dan. Pushing is yours, not Claude Code's.
3. Run I1 to I3 as each stream arrives.
4. Merge `dev` into `main` when the demo works.

---

# DEV LOG (Claude Code appends below this line only)

# ===== [P1] REPO LAYOUT, CONTRACTS, DOCKER BASE: DONE =====

28 December 2026, branch `s1/repo-setup`

**Built**

* Supplied `contracts/` and `stream_1/` files committed unchanged (except this entry). Both CSVs have the contract columns; `CHECKSUMS.sha256` and `SOURCE.md` added, pinned 2026-12-28.
* `Dockerfile`, `docker-compose.yml` (db, api, pipeline, mock, web), `.env.example`, `.gitignore`, `.dockerignore`, `requirements.txt`, and `pyproject.toml` with the ruff and pytest settings.
* Folder layout from PIPELINE.md section A, plus `stream_2`, `stream_3` and `stream_4` with a `.gitkeep`.
* `.github/CODEOWNERS`, active, because contract 6 has all four handles. First versions of both READMEs.

**Tests**

* Image builds, including the supercronic SHA-1 check. `docker compose up` starts db, api and pipeline; health returns 200; the pipeline container connects to the database at `db:5432`.
* ruff clean. pytest in the container: 1 passed.

**Stubs in use**

* `/api/v1/health` returns only `status`. The other contract 5 fields and the 503 when the database is down come with the real API.
* The pipeline service runs `sleep infinity`. Replaced by migrate, bootstrap and supercronic.
* `test_placeholder.py`. Replaced by the real tests.

**Notes**

* The `mock` and `web` services are defined but were not started: `contracts/openapi.json` and `stream_4/Dockerfile` do not exist yet.
* Section 9 above still lists the GitHub handles as open, but contract 6 has them. The contract was followed.
* pytest shows one deprecation warning: Starlette's test client now prefers `httpx2` over `httpx`. The pinned version was kept.

**NEXT STEPS**

* Jilton: run P2.
* Jilton: check that the four handles in CODEOWNERS are right and have write access to the repo.
* Jilton: push `dev` after P3, as in section 11. Nothing has been pushed.

# ===== [P2] DATABASE SCHEMA AND MIGRATIONS: DONE =====

28 December 2026, branch `s1/database`

**Built**

* `stream_1/db/migrations/0001_initial_schema.sql`: the ten tables of contract 2 with their keys, checks and indexes, and the active `rule-v1` row.
* Migration runner: new files in name order, one transaction each, recorded in `schema_migrations`, under a PostgreSQL advisory lock. Command: `python -m stream_1.pipeline migrate`.
* `stream_1/common/settings.py` and `stream_1/common/db.py`.
* `contracts/schema.sql`, generated with `python -m stream_1.db.migrations.schema_copy`.
* The api and pipeline containers run `migrate` when they start, and stop if it fails.
* Test fixtures that create `maize_test`, rebuild it from the migrations, and refuse to use the main database.

**Tests**

* ruff clean. pytest in the container: 90 passed.
* Full start on a clean volume, in a separate throwaway compose project: api and pipeline started together, the migration was applied once, `rule-v1` is active, health returns 200.

**Stubs in use**

* None new. The pipeline service still sleeps after `migrate`; replaced by bootstrap and supercronic.

**Notes**

* Contract 2 says some rows are never updated or deleted. It names no trigger for this, so the database does not enforce it; the commands must.
* Contract 2 gives no default for `started_at` and `resolved_at`, so both are required and must be supplied by the commands.
* Two rules in the contract's text became checks: `finished_at` is null while `running`, and `training_window` is null for `rule_3m`.
* `schema_copy` is a developer helper, not a pipeline command.

**NEXT STEPS**

* Jilton: run `docker compose up -d` once, so that the running api and pipeline containers are recreated and migrate the main database.
* Jilton: run P3. Push `dev` after it, as in section 11. Nothing has been pushed.

# ===== [P3] API CONTRACT, OPENAPI SPEC AND MOCK: DONE =====

28 December 2026, branch `s1/api-contract`

**Built**

* Pydantic models for every endpoint of contract 5 and for the error shape, each response with one example. The four market names are from contract 1; the prices and scores are made up.
* All 11 routes with parameters, response model and declared error codes. `health` reads the database; every other route returns 503 `not_implemented`.
* One error shape for everything: validation errors, unknown URLs, wrong methods, a database that is down, and unexpected errors, which are logged and return no details.
* `python -m stream_1.pipeline export-openapi`, and the committed `contracts/openapi.json`.
* The mock serves that file with Prism on port 4010. The API allows the origins in `CORS_ORIGINS`, separated by commas.

**Decisions by Jilton in this task**

* Contract 5 had no code for three cases. Added to its error table: 500 `internal_error`, declared on every route; 404 `not_found` for an unknown URL and 405 `method_not_allowed` for a wrong method, neither listed in the spec.

**Tests**

* ruff clean. pytest in the container with the mock running: 143 passed. The three mock tests are skipped when the mock is not running.

**Stubs in use**

* Ten routes return `not_implemented`. Replaced by the real queries and admin actions.
* `test_placeholder.py` is removed; real tests replace it.

**Notes**

* FastAPI drops nulls from examples when it builds the spec, but contract 5 wants explicit nulls. `stream_1/api/spec.py` adds the examples afterwards, and a test checks it.
* `not_implemented` is declared in the spec, because the routes return it now. Removing it from a route later changes `openapi.json` after the `v1.0` tag, so the change rule in `contracts/README.md` applies unless Jilton exempts it.
* The three months in the accuracy response may be null, for a database without matured or scored months. Contract 5 does not mention that case.
* `X-Admin-Key` is declared as a security scheme, so the mock returns 401 for an admin call without it.

**NEXT STEPS**

* Jilton: push `dev` and the tag, so that Jack can start: `git push origin dev` and `git push origin v1.0`. Nothing has been pushed.
* Jilton: decide whether removing `not_implemented` from the spec needs the contract change rule.
* Jilton: run `docker compose up -d --force-recreate api pipeline` once, so that the running containers use the new code. Then run P4.
* Jack: start the mock with `docker compose --profile mock up -d mock` and generate types from `contracts/openapi.json`.

# ===== [P4] MAIZE PRICE INGEST: DONE =====

28 December 2026, branch `s1/ingest`

**Built**

* `stream_1/ingest/clean.py`: the 8 steps of contract 1, with a count of dropped rows per reason.
* `stream_1/ingest/sources.py`: the pinned source with its SHA-256 check, and the HDX source (60 second timeout, 3 attempts, 10 seconds apart).
* `python -m stream_1.pipeline ingest --month M [--source pinned|hdx]`: inserts new market-months only, logs "revisions ignored", and prints a summary.
* `stream_1/pipeline/runs.py`: writes the `pipeline_runs` row in its own transactions, for every later command to use. `stream_1/common/months.py`: month arithmetic.

**Decisions by Jilton in this task**

* Rows were added but month M is not in the file: `waiting`. The rows are kept, and the later steps do not run.
* From HDX, month M is in the file and not stored, but older than the latest stored month - 3: `skipped`, with a log warning.

**Tests**

* ruff clean. Full suite in the container: 169 tests, all passed, including the three mock tests with the mock running.
* All golden numbers that need no label match: 20 markets, 1,257 market-months, 248 months, median 5, mean 5.07, range 1 to 16, cap binds in 32 months, 7 markets with 36 months, 5 with 63.
* Checked by hand, outside the tests and without a database: the real HDX file downloads and cleans. It has 20 markets and 1,261 market-months, up to 2026-11.

**Stubs in use**

* None new.

**Notes**

* `--month` is required on `ingest`, because contract 3 says every monthly command takes it and `pipeline_runs.month` cannot be null. `run --scheduled` has no month, so the prompt that builds it must say which month its ingest row gets.
* Stored markets are never updated, so a later change of name or coordinates in the WFP file is ignored.
* An empty coordinate is looked up in the pinned `wfp_markets_ken.csv`, also when the prices come from HDX.
* A price that is text and not a number stops the ingest. Only an empty, zero or negative price is dropped. The pinned file has none of these in the two series.
* With an empty database, HDX loads the full history, because there is no latest stored month yet.
* The main database was not filled: bootstrap needs `prices_monthly` to be empty.

**NEXT STEPS**

* Jilton: run P5, which adds the sample files for Nehemiah and Dan, then push `dev` as in section 11. Nothing has been pushed.
* Jilton: do not run `ingest` on the main database before bootstrap has run, or bootstrap will do nothing.
* Jilton: decide the month of the ingest row for `run --scheduled` before the prompt that builds it.

# ===== [P5] STUBS, ADAPTERS, HANDOFF VALIDATION: DONE =====

28 December 2026, branch `s1/stubs-adapters`

**Built**

* `stream_1/stubs/stream2_stub.py` and `stream3_stub.py`: the eight functions of contract 3.
* `stream_1/adapters/`: `stream2()` and `stream3()` return the stub or the real module, from `STREAM2_IMPL` and `STREAM3_IMPL`. With `real`, a missing `contract_api.py` or function raises `AdapterError`, which names what is missing. No fallback.
* `stream_1/common/handoff.py` and `python -m stream_1.pipeline validate-handoff --kind K --path FILE`: lists every broken rule of contract 4, exit code 1.
* `python -m stream_1.pipeline export-samples`, and the committed `contracts/samples/`: prices (1,257 rows), markets (20) and features with label (1,257, of which 48 have a null label).

**Tests**

* ruff clean. Full suite in the container: 223 tests, all passed, including the three mock tests with the mock running.
* The remaining golden numbers match: 1,209 labelled, 313 positive (25.89%), 47.96% in February and March, 3.96% in July. Every row of the table in contract 1 is now tested.
* Checked by hand: `export-samples` with `STREAM2_IMPL=real` stops with the clear error and leaves the samples unchanged.

**Stubs in use**

| Stub | State | Replaced by |
| :-- | :-- | :-- |
| `build_features` | Complete | Nehemiah, I1 |
| `label_market_months` | Complete | Nehemiah, I1 |
| `rule_predict` | Complete | Nehemiah, I1 |
| `evaluate` | Complete except `pr_auc` and `brier`, always null | Nehemiah, I1 |
| `apply_gate` | Complete | Dan, I2 |
| `top_k_alerts` | Complete | Dan, I2 |
| `model_predict` | **Fake**: 0.26 + 0.5 x chg_1m, clipped to 0 to 1; the artifact is not read | Dan, I2 |
| `train_model` | **Fake**: writes a small JSON file that says it is a stub; model is `stub` | Dan, I2 |

From earlier tasks, still in place: ten API routes return `not_implemented`, and the pipeline service sleeps after `migrate`.

**Notes**

Where the contracts leave a detail open, the stubs read them as follows. Nehemiah and Dan should match this, or object.

* `n_months_cap_binds` and `n_months` count every reporting market-month in outcomes, also those with a null label, because a market reports if it has a price. Null labels are left out of the other counts.
* A ratio with nothing to divide by (no judged alerts, no spikes) is null, not 0.
* `evaluate` stops with an error if a prediction has no row in outcomes, because outcomes must hold all reporting markets.
* `markets_reporting` in `top_k_alerts` is one whole number, so the function ranks one month per call and refuses more.
* `n_rows` from the fake `train_model` counts labelled rows only.
* `validate-handoff` accepts only `rule-v1` and `xgboost` as the version in an evaluation_results file, as contract 4 says for offline files.
* The samples come from the adapter, so with `STREAM2_IMPL=real` the features sample comes from Nehemiah's code.

**NEXT STEPS**

* Jilton: push `dev`, so that Nehemiah and Dan get the samples, as in section 11. Nothing has been pushed.
* Jilton: decide the month of the ingest row for `run --scheduled` before the prompt that builds it (still open from P4). Then run P6.
* Nehemiah: start from `contracts/samples/prices.parquet` and `markets.parquet`; compare your functions with `stream2_stub.py`; check files with `validate-handoff`.
* Dan: use `contracts/samples/features.parquet` until Stream 2 publishes its own; compare your gate and top-K with `stream3_stub.py`.

# ===== [P6] MONTHLY PIPELINE, BACKFILL AND SCHEDULE: DONE =====

28 December 2026, branch `s1/pipeline`

**Built**

* Steps: `outcomes`, `score`, `evaluate`, `train`. Each is one transaction, plus its `pipeline_runs` row.
* Model commands: `promote`, `import-model`, `import-evaluation`.
* Chains: `run --month`, `run --scheduled`, `backfill`, `bootstrap`, under one advisory lock.
* `stream_1/pipeline/crontab`: `run --scheduled` every day at 06:00 Nairobi time. The pipeline container now runs migrate, bootstrap, then supercronic.
* Stream 2 and 3 functions are reached only through the adapters.

**Decisions by Jilton in this task**

* `run --scheduled`: the ingest row gets the month after the newest stored one (the current Nairobi month if nothing is stored), with status `success` if rows were added, otherwise `waiting`. This closes the item open since P4.
* A version is evaluated only over the months it has a set for, not over the whole window.
* `outcomes`, `evaluate` and `train` end as `skipped` if month M has no stored price, like `score`.
* `score` also refuses the reverse mismatch: a version that is not a stub while `STREAM3_IMPL` is `stub`.

**Tests**

* ruff clean. Full suite in the container: 271 tests, 268 passed, 3 skipped (the mock was not running). Run as four parts side by side, each with its own test database.
* The full test on the pinned data (bootstrap, train 2025-03, promote, backfill 2025-03 to 2026-09) passes every check in the prompt.
* Checked by hand in a throwaway compose project on a clean volume: migrate, bootstrap (under a minute) and supercronic start, and `run --scheduled` ends as `waiting`. The 06:00 trigger itself was not waited for.

**Stubs in use**

* None new. `model_predict` and `train_model` are still fake, so every live set made now has a `stub-` version. The pipeline service no longer sleeps.

**Notes**

Details the documents leave open, read as follows. Object if one is wrong.

* A window is 12 or 6 calendar months. 2023-11 has no price anywhere, so windows over it hold one month less (`n_months`).
* In 2024-02 no market can be scored by the rule, because of that gap. The month still counts for `rule-v1`: its spikes are missed ones (section 3, row 8).
* `evaluate` cannot see the version, so Stream 1 sets `brier` to null for `rule-v1`.
* `train` passes only labelled rows to `train_model`. `n_rows`, `n_positive` and `best_iteration` are printed but not stored, because contract 2 has no column for them.
* `import-model` takes `--path`, `--training-window` and `--params-path`. It builds the ID as `train` does, with M = training end + 3 and the stored prices, so a second artifact for the same data and code is refused. It writes no `pipeline_runs` row, and neither do `promote` and `import-evaluation`.
* `import-evaluation` does not add `lift_over_rule`.
* The ingest row of `bootstrap` has trigger `backfill`.
* The version ID contains `GIT_SHA`, which is `dev` unless the image is built with it. Then a code change alone does not give a new ID, and `train` is skipped.
* If `bootstrap` is interrupted after its ingest, it does nothing the next time, because prices are stored. `run --scheduled` then continues after the last evaluated month, or from 2006 if none was evaluated. `backfill` repairs it by hand.

**NEXT STEPS**

* Jilton: run `docker compose up -d --force-recreate api pipeline` once. The pipeline container then bootstraps the main database, which is still empty, and starts the schedule. Do not promote a stub version there; `rule-v1` stays active until I2.
* Jilton: run P7. The API can now read real rows from every table.
* Nehemiah: `evaluate` gets only the months a version has a set for. Offline results come in with `import-evaluation`.
* Dan: `train_model` gets rows with a 0 or 1 label only, and must return model `xgboost` and write the artifact to the given path. `model_predict` gets only the rows that the gate sends to `model`.

# ===== [P7] READ ENDPOINTS ON REAL DATA: DONE =====

28 December 2026, branch `s1/api-read`

**Built**

* `stream_1/api/queries.py`: the reads behind all nine GET routes. No route, parameter or response model changed, and `contracts/openapi.json` is unchanged.
* The shown set and K come from one SQL fragment, from stored rows only, as in contract 2.
* Every GET route returns 503 `database_unavailable` when the database is down, health included.

**Tests**

* ruff clean. Full suite in the container: 325 tests, 322 passed, 3 skipped (the mock was not running). The three mock tests passed in a separate run with the mock on. Run as four parts side by side, each with its own test database.
* `test_api_read.py`: every GET route on a small seeded database (`api_seed.py`) and on an empty one, with every error the GET routes can return.
* `test_api_conformance.py`: Schemathesis, 25 examples per endpoint. The nine GET routes pass all four checks. The two admin routes pass three; for "no server error" they are allowed only their 503 `not_implemented`, until they are built.
* Checked by hand in a throwaway compose project on a clean volume: alerts for 2026-09 returns Kibuye (Kisumu) as the one alert, with Eldoret town and Kangemi not scored. With its database stopped, health and alerts return 503.

**Stubs in use**

* None new. The two admin routes still return `not_implemented`. The main database has `rule-v1` sets only.

**Notes**

* The GET routes never return `not_implemented` now, but still declare it, because removing it changes the frozen spec (open since P3).
* The test that all routes are not implemented now covers the admin routes only. The API tests that would have read the main database now use the test database.
* With the database container stopped, the 503 takes about 7 seconds, because the host name `db` must first fail to resolve.

Details the documents leave open, read as follows. Object if one is wrong.

* A scored month is one with a set of any version, also a set with unscored markets only (2024-02 for the rule). `is_latest` and the default month use it, whatever version is asked for. So a version without a set in that month gives `month_not_scored`.
* `markets_reporting` in alerts counts the stored rows of the set, like K, so a late price does not change it.
* `replayed` is true only for trigger `backfill`, not for `manual`.
* Accuracy: `last_matured_month` is the newest data month - 3, `latest_month` is the newest scored month. If no scored month is matured, the first two months are null and every scored month is covered.
* An alert without a row in `outcomes` is `pending`; with a null label it is `no_data`.
* A market without any price is left out of `/markets`, which requires a first and a last month. Its price list is empty.
* `/alerts` on an empty database returns 404 `month_not_scored`.

**NEXT STEPS**

* Jilton: run `docker compose up -d --force-recreate api` once, so that the running API uses the new code. Nothing has been pushed.
* Jilton: run P8. When the admin routes are built, move them to all four Schemathesis checks.
* Jilton: decide whether `not_implemented` leaves the spec, under the contract change rule.
* Jack: the real API on port 8000 now answers every GET route with the same spec as the mock.

# ===== [P8] PROTECTED RETRAIN AND PROMOTE: DONE =====

28 December 2026, branch `s1/api-admin`

**Built**

* `stream_1/api/admin.py`: the key check, retrain and promote. They reuse `train` and `promote` of the pipeline. `contracts/openapi.json` is unchanged.
* The key is compared in constant time and never logged. An empty `ADMIN_API_KEY` gives 503 `admin_disabled`, whatever key is sent.
* Retrain logs its `pipeline_runs` row (trigger `api`) before it answers, so the response has the ID. It then trains in the background of the API container, and the row ends as `success`, `skipped` or `failed`.
* The check for a running training and the insert of the row are one step under a database lock, so two simultaneous calls cannot both start.
* `record_run` and `train` accept a row that is already logged. The commands behave as before.

**Tests**

* ruff clean. Full suite in the container: 358 tests, 355 passed, 3 skipped (the mock was not running). Run as three parts side by side, each with its own test database.
* `test_api_admin.py`: both routes with a key, and every case in the prompt.
* `test_api_conformance.py`: the admin routes now pass all four Schemathesis checks, without a key as in DEVOPS section D.
* The test that the admin routes are not implemented is removed, because they are built. `test_bad_body` now sends a key.
* Checked by hand on a real server with a throwaway database and a training slowed to 5 seconds: retrain answers at once, a second call gives 409, and the row is finished also when the client disconnects or the server is asked to stop during the training.

**Stubs in use**

* None new. `train_model` is still fake, so a retrain now registers a `stub-` candidate.

**Notes**

* No route returns `not_implemented` now, but it is still declared, because removing it changes the frozen spec (open since P3).
* If the API container is killed during a training, or the database is down when it ends, the row stays `running`. It stops blocking after 30 minutes.

Details the documents leave open, read as follows. Object if one is wrong.

* Retrain without a month on a database without prices returns 422 `invalid_request`, because there is no default month. No row is logged.
* A month without prices is accepted with 202, and its row ends as `skipped`, like the `train` command.
* A training started by command also blocks a retrain. A retrain never blocks the command.
* A body that is not JSON gives 422 before the key is checked, because FastAPI reads the body first. Nothing runs.

**NEXT STEPS**

* Jilton: set `ADMIN_API_KEY` in `.env`, then run `docker compose up -d --force-recreate api` once, so that the running API uses the new code. Nothing has been pushed.
* Jilton: do not promote a stub version on the main database; `rule-v1` stays active until I2.
* Jilton: decide whether `not_implemented` leaves the spec, under the contract change rule.
* Dan: a retrain runs `train_model` inside the API container. With `STREAM3_IMPL=real` it registers an `xgb-` candidate.

# ===== [P9] CI, READMES AND FINAL VERIFICATION: DONE =====

28 December 2026, branch `s1/ci-docs`

**Built**

* `.github/workflows/ci.yml`: every check of DEVOPS section E, on every push and pull request.
* Root `README.md` and `stream_1/README.md`, completed from the outlines in DEVOPS section F.
* Notes in `contracts/05_api.md`, and a test that a malformed body is refused before the key is checked. `_scaffold` in `api/routes.py` is now `_with_reserved`; behaviour and `contracts/openapi.json` are unchanged.

**Decisions by Jilton in this task**

* Retrain without a month on an empty database returns 422 `invalid_request`.
* A malformed JSON body returns 422 before the key is checked.
* `not_implemented` stays in the spec as reserved. No route returns it. `openapi.json` does not change. This closes the item open since P3.
* `ADMIN_API_KEY` is set in Jilton's `.env`. It is never printed, logged or committed. Tests set their own key and do not depend on it.

**Definition of done**

| Point | Result | Proof |
| :-- | :-- | :-- |
| `docker compose up` serves the real data | Met | After `docker compose down -v`: db and api healthy in 19 seconds, bootstrap finished and the schedule loaded in 52. Alerts, accuracy, evaluation, data-health and pipeline-runs return 200 with real rows; the latest month was then 2026-09 |
| A monthly run starts by hand | Met | `run --month 2026-09` ended with exit code 0. After a second run, a dump of every table except `pipeline_runs` was identical |
| A monthly run starts on schedule | Met | supercronic logged `read crontab` with time zone Africa/Nairobi. The crontab's command, on a temporary every-minute schedule, was started twice by supercronic and succeeded both times (`waiting`). The 06:00 trigger itself was not waited for |
| The golden-number tests pass | Met | In the full suite below, on the pinned file, whose checksums match |

`run --scheduled` by hand ended as `success`: HDX was reached and had two new months, 2026-10 and 2026-11 (4 market-months). Both were scored. Repeating it gave `waiting`.

**Tests**

* ruff clean. Full suite in the container: 359 tests, 359 passed, none skipped (the mock was running). Run as three parts side by side, each with its own test database.
* The steps of `ci.yml` were run on a fresh clone in a plain `python:3.12` container with its own PostgreSQL 16, no `.env` and no admin key: all pass (356 passed, 3 mock tests skipped). The workflow has not run on GitHub yet, because nothing is pushed.
* Every documented command was tried. Those that would change the main database, such as `train`, `promote` and the imports, ran on a throwaway database. The steps for a new pinned file were tried with the present file only.

**Stubs in use**

None new. All stubs still in use:

| Stub | Real or fake | Replaced by |
| :-- | :-- | :-- |
| `build_features`, `label_market_months`, `rule_predict` | Complete and correct | Nehemiah, I1 |
| `evaluate` | Complete except `pr_auc` and `brier`, which are null | Nehemiah, I1 |
| `apply_gate`, `top_k_alerts` | Complete and correct | Dan, I2 |
| `model_predict` | **Fake scores** | Dan, I2 |
| `train_model` | **Fake artifact** | Dan, I2 |
| Dashboard | None; the mock on port 4010 stands in | Jack, I3 |

The main database holds `rule-v1` sets only.

**What failed**

* The device froze during this task. The work was resumed from the uncommitted files, and step 3 was done again from nothing.
* Two lines in `api/routes.py` were longer than 100 characters, so ruff failed. Fixed.
* After `docker compose down -v` an old mock container could not start, because `down` without the profile leaves it behind on a deleted network. The reset steps in `stream_1/README.md` now name the profile.

**Notes**

* The main database is now ahead of the pinned file: its latest month is 2026-11. A reset goes back to 2026-09 until the next scheduled run.
* The ingest log shows the full HDX download address, which contains a temporary signature of HDX's storage. It is not one of our secrets. Not changed; Jilton may decide to hide it.
* Section 9 says that CODEOWNERS is commented out until the handles arrive. The handles are in contract 6 and CODEOWNERS is active.

**NEXT STEPS**

1. **Jilton, now:** push `dev` (`git push origin dev`), and the tag if it is not there yet (`git push origin v1.0`). Check that the first CI run is green. Check that the four CODEOWNERS handles have write access.
2. **Nehemiah delivers** `stream_2/contract_api.py` with `build_features`, `label_market_months`, `rule_predict` and `evaluate` (contract 3), with `pr_auc` and `brier` filled. Also an evaluation_results Parquet file with the ablation and expanding-window results, with `rule-v1` or `xgboost` as the version, and the 32 months with more than 5 markets reported separately.
3. **I1, Stream 2:** merge, set `STREAM2_IMPL=real`. Accepted when features, labels and rule scores equal the stub's on the pinned data (1e-9), the golden numbers pass, and `pr_auc` and `brier` are filled.
4. **Dan delivers** `stream_3/contract_api.py` with `apply_gate`, `model_predict`, `top_k_alerts` and `train_model` (contract 3). Gate 0.34, seed 42, rule score unclipped, native XGBoost JSON. The demo model trains on months up to 2024-12.
5. **I2, Stream 3:** merge, set `STREAM3_IMPL=real`, build with `GIT_SHA=$(git rev-parse --short HEAD) docker compose build`, and reset the volumes once. Then `train --month 2025-03`, `promote`, `backfill --from 2025-03 --to 2026-09`, and load Nehemiah's file with `import-evaluation`. Accepted when the gate and top-K equal the stub's, a model trains, is promoted and is replayed from 2025-03, and no stub rows remain.
6. **Nehemiah, after I2:** sign off the first real model. Until then the demo runs on `rule-v1`.
7. **Jack delivers** `stream_4/` with a Dockerfile serving container port 5173 (host 5180), and five screens built on types from `contracts/openapi.json`. "Risk score", never "probability"; show `not_scored` and `no_data`.
8. **I3, Stream 4:** merge, take `web` out of its profile, add the dashboard job to CI. Accepted when all five screens show real data and `docker compose up` starts all four services.
9. **Everyone:** object to contracts v1.0 with a reason before integration, or they stand.
10. **Jilton:** merge `dev` into `main` when the demo works. We aim to be demo-ready on 29 December; the official date is still open.

**Demo steps**

1. The day before: `docker compose --profile mock down -v`, then `docker compose up -d`. Wait about a minute, until `docker compose logs pipeline` shows `read crontab`. After I2, repeat the training, promotion and backfill of step 5.
2. Open the dashboard at http://localhost:5180, or http://localhost:8000/docs if Stream 4 is late.
3. Show `/health`, then `/alerts`: the ranked markets, and the ones that could not be scored with the reason.
4. Show `/accuracy` and `/evaluation`: how past alerts turned out, compared with the rule.
5. Run a month by hand twice: `docker compose run --rm api python -m stream_1.pipeline run --month 2026-09`. The second run changes nothing. Show both in `/pipeline-runs`.
6. Run `run --scheduled`. After a reset it fetches the newer months from HDX, now 2026-10 and 2026-11, and `/alerts` moves to the newest one. Without internet, skip this step.
7. Say the limits: the score is not a probability, the model is under evaluation, the data is thin, and replayed alerts were not live warnings. Never show stub scores as results.

If a stream is late, follow section 8: Stream 2, use its stubs; Stream 3, keep `rule-v1` active; Stream 4, use the API docs page.
