"""A small made-up database for the tests of the GET routes.

The newest data month is 2026-09, so 2026-06 is the last matured month. The sets:

2025-12  rule-v1 only
2026-01  no set
2026-03  rule-v1, stub-a
2026-06  rule-v1, stub-b, then stub-a from a later run, so stub-a is shown
2026-08  rule-v1, with unscored markets only
2026-09  rule-v1 with 6 ranks, and stub-b with 5 ranks and 1 unscored market
"""

import psycopg

NAMES = {1: "Kibuye", 2: "Ahero", 3: "Wakulima", 4: "Busia", 5: "Garissa", 6: "Lodwar"}
UNREPORTED = 7


def _run(conn: psycopg.Connection, month: str, trigger: str, step: str = "score") -> int:
    row = conn.execute(
        "INSERT INTO pipeline_runs (month, step, trigger, started_at, finished_at, status)"
        " VALUES (%s, %s, %s, now(), now(), 'success') RETURNING pipeline_run_id",
        (month, step, trigger),
    ).fetchone()
    assert row is not None
    return row[0]


def _set(
    conn: psycopg.Connection, version: str, month: str, trigger: str,
    scored: list[int], unscored: list[int] | None = None,
) -> None:  # fmt: skip
    """Store a set. The markets in scored get ranks 1, 2, 3 ... and scores 0.9, 0.8 ..."""
    run = _run(conn, month, trigger)
    source = "rule" if version == "rule-v1" else "model"
    for rank, market in enumerate(scored, start=1):
        conn.execute(
            "INSERT INTO predictions (model_version_id, pipeline_run_id, market_id, month,"
            " score, rank, source) VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (version, run, market, month, round(1 - rank / 10, 1), rank, source),
        )
    for market in unscored or []:
        conn.execute(
            "INSERT INTO unscored_markets (model_version_id, pipeline_run_id, market_id, month,"
            " reason) VALUES (%s, %s, %s, %s, 'no_price_3_months_ago')",
            (version, run, market, month),
        )


def seed(conn: psycopg.Connection) -> None:
    """Fill the empty tables. The caller owns the transaction."""
    with conn.cursor() as cursor:
        cursor.executemany(
            "INSERT INTO markets VALUES (%s, %s, %s, 37)",
            [(m, name, -m) for m, name in NAMES.items()] + [(UNREPORTED, "Never reported", 0)],
        )
        # Market 1 has a gap in 2026-07; market 5 reported 2026-06 late, after the scoring
        months = {
            "2025-12": [1, 2], "2026-03": [1, 2, 3], "2026-06": [1, 2, 3, 4, 5],
            "2026-08": [1, 2], "2026-09": [1, 2, 3, 4, 5, 6],
        }  # fmt: skip
        cursor.executemany(
            "INSERT INTO prices_monthly (market_id, month, price_kes_per_kg) VALUES (%s, %s, %s)",
            [(m, month, 40 + m) for month, markets in months.items() for m in markets],
        )
        cursor.executemany(
            "INSERT INTO model_versions (model_version_id, created_at, model, params_json,"
            " training_window, status) VALUES (%s, %s, 'stub', '{}', '2020-01..2024-12', %s)",
            [
                ("stub-a", "2050-01-01T00:00:00Z", "retired"),
                ("stub-b", "2050-01-02T00:00:00Z", "candidate"),
            ],
        )
    _set(conn, "rule-v1", "2025-12", "backfill", [1, 2])
    _set(conn, "rule-v1", "2026-03", "backfill", [1, 2, 3])
    _set(conn, "stub-a", "2026-03", "backfill", [3, 1, 2])
    _set(conn, "rule-v1", "2026-06", "backfill", [1, 2, 3, 4])
    _set(conn, "stub-b", "2026-06", "backfill", [4, 3, 2, 1])
    _set(conn, "stub-a", "2026-06", "backfill", [2, 1, 3], [4])
    _set(conn, "rule-v1", "2026-08", "scheduled", [], [1, 2])
    _set(conn, "rule-v1", "2026-09", "scheduled", [1, 2, 3, 4, 5, 6])
    _set(conn, "stub-b", "2026-09", "manual", [6, 5, 4, 3, 2], [1])
    with conn.cursor() as cursor:
        cursor.executemany(
            "INSERT INTO outcomes VALUES (%s, %s, %s, '2026-10-01T06:00:00Z')",
            [
                (1, "2025-12", 1), (2, "2025-12", 0),
                (1, "2026-03", 0), (2, "2026-03", 0), (3, "2026-03", 1),
                (1, "2026-06", 0), (2, "2026-06", 1), (3, "2026-06", None), (4, "2026-06", 1),
            ],
        )  # fmt: skip
        cursor.executemany(
            "INSERT INTO evaluation_results VALUES (%s, %s, %s, %s)",
            [
                ("rule-v1", "matured_12m_to_2026-06", "precision_at_k", 0.5),
                ("rule-v1", "matured_12m_to_2026-06", "brier", None),
                ("rule-v1", "matured_12m_to_2026-06_febmar", "precision_at_k", 0.7),
                ("rule-v1", "matured_12m_to_2026-05", "precision_at_k", 0.4),
                ("rule-v1", "matured_6m_to_2026-06", "precision_at_k", 0.6),
                ("stub-a", "matured_6m_to_2026-06", "precision_at_k", 0.1),
            ],
        )
        cursor.executemany(
            "INSERT INTO data_health VALUES (%s, %s, %s, %s, %s)",
            [("2026-09", 8, 2, 3, 1), ("2026-06", 4, 1, 2, 0)],
        )
