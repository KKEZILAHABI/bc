# Contracts v1.0

Six contracts that let four streams build separately and still fit together. Owner: Jilton (Stream 1).

| # | File | Covers |
| :-- | :-- | :-- |
| 1 | `01_data_domain.md` | Series, units, months, label, features, K, gate, scores |
| 2 | `02_database_schema.md` and `schema.sql` | Tables, keys, migrations |
| 3 | `03_model_interface.md` | Function signatures, commands, model artifacts |
| 4 | `04_handoff_files.md` and `samples/` | Parquet columns and types |
| 5 | `05_api.md` and `openapi.json` | Endpoints, fields, errors |
| 6 | `06_repo_process.md` | Layout, ownership, Docker, branches, versions |

`schema.sql` and `openapi.json` are generated. Never edit them by hand.

## Change rule

After the `v1.0` tag, a change needs a pull request titled `contract-change: ...`, approved by the producer and the consumer. The same pull request updates the version line above, the mock (through `openapi.json`) and the tests.
