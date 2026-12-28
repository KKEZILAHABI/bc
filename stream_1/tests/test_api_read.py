"""The GET routes on a small seeded database and on an empty one."""

from typing import Any

import psycopg
import pytest
from fastapi.testclient import TestClient

from stream_1.api.main import app
from stream_1.api.routes import get_connection
from stream_1.tests.api_seed import NAMES, UNREPORTED, seed

GET_ROUTES = [
    "/health",
    "/markets",
    "/markets/1/prices",
    "/alerts",
    "/accuracy",
    "/evaluation",
    "/data-health",
    "/model-versions",
    "/pipeline-runs",
]


@pytest.fixture
def seeded(client: TestClient, db: psycopg.Connection) -> TestClient:
    seed(db)
    return client


def get(client: TestClient, path: str) -> dict[str, Any]:
    response = client.get("/api/v1" + path)
    assert response.status_code == 200, response.text
    return response.json()


def error(client: TestClient, path: str) -> tuple[int, str]:
    response = client.get("/api/v1" + path)
    body = response.json()
    assert set(body) == {"error"} and set(body["error"]) == {"code", "message"}
    return response.status_code, body["error"]["code"]


# --- health, markets and prices ---


def test_health(seeded: TestClient) -> None:
    body = get(seeded, "/health")
    assert (body["latest_data_month"], body["active_model_version_id"]) == ("2026-09", "rule-v1")


def test_markets_are_sorted_by_name(seeded: TestClient) -> None:
    markets = get(seeded, "/markets")["markets"]
    assert [m["name"] for m in markets] == sorted(NAMES.values())
    assert markets[0] == {
        "market_id": 2,
        "name": "Ahero",
        "latitude": -2.0,
        "longitude": 37.0,
        "first_month": "2025-12",
        "last_month": "2026-09",
        "months_reported": 5,
    }


def test_prices_have_every_month_with_gaps_as_null(seeded: TestClient) -> None:
    body = get(seeded, "/markets/1/prices")
    assert (body["market_id"], body["name"], body["unit"]) == (1, "Kibuye", "KES/kg")
    assert [(p["month"], p["price_kes_per_kg"]) for p in body["prices"]] == [
        ("2025-12", 41),
        ("2026-01", None),
        ("2026-02", None),
        ("2026-03", 41),
        ("2026-04", None),
        ("2026-05", None),
        ("2026-06", 41),
        ("2026-07", None),
        ("2026-08", 41),
        ("2026-09", 41),
    ]


def test_prices_of_a_market_without_prices(seeded: TestClient) -> None:
    assert get(seeded, f"/markets/{UNREPORTED}/prices")["prices"] == []


@pytest.mark.parametrize("market_id", [99, -1, 2**31, 2**63, 10**30])
def test_unknown_market(seeded: TestClient, market_id: int) -> None:
    assert error(seeded, f"/markets/{market_id}/prices") == (404, "market_not_found")


# --- alerts ---


def test_alerts_default_month_with_an_unscored_market(seeded: TestClient) -> None:
    body = get(seeded, "/alerts")
    alerts = body.pop("alerts")
    assert body == {
        "month": "2026-09",
        "is_latest": True,
        "latest_data_month": "2026-09",
        "k": 5,
        "markets_reporting": 6,
        "alerts_shown": 5,
        "not_scored_count": 1,
        "model_version_id": "stub-b",
        "model": "stub",
        "is_stub": True,
        "replayed": False,
        "not_scored": [
            {"market_id": 1, "market_name": "Kibuye", "reason": "no_price_3_months_ago"}
        ],
    }
    assert [(a["rank"], a["market_id"]) for a in alerts] == [(1, 6), (2, 5), (3, 4), (4, 3), (5, 2)]
    assert alerts[0] == {
        "rank": 1,
        "market_id": 6,
        "market_name": "Lodwar",
        "latitude": -6.0,
        "longitude": 37.0,
        "price_kes_per_kg": 46.0,
        "score": 0.9,
        "source": "model",
    }


def test_rule_list_stops_at_k(seeded: TestClient) -> None:
    body = get(seeded, "/alerts?model_version_id=rule-v1")
    assert (body["month"], body["model_version_id"], body["model"]) == (
        "2026-09",
        "rule-v1",
        "rule_3m",
    )
    assert (body["is_stub"], body["replayed"]) == (False, False)
    # Six markets are ranked, but K is 5
    assert (body["markets_reporting"], body["k"], body["alerts_shown"]) == (6, 5, 5)
    assert [a["market_id"] for a in body["alerts"]] == [1, 2, 3, 4, 5]
    assert {a["source"] for a in body["alerts"]} == {"rule"}


def test_shown_set_is_the_one_from_the_latest_run(seeded: TestClient) -> None:
    body = get(seeded, "/alerts?month=2026-06")
    assert (body["model_version_id"], body["is_latest"]) == ("stub-a", False)
    assert (body["replayed"], body["latest_data_month"]) == (True, "2026-09")
    # Five markets have a price now, but one came after the scoring: K counts stored rows
    assert (body["markets_reporting"], body["k"], body["alerts_shown"]) == (4, 4, 3)
    other = get(seeded, "/alerts?month=2026-06&model_version_id=stub-b")
    assert [a["market_id"] for a in other["alerts"]] == [4, 3, 2, 1]


def test_shown_set_is_the_rule_if_there_is_no_other(seeded: TestClient) -> None:
    body = get(seeded, "/alerts?month=2025-12")
    assert (body["model_version_id"], body["k"], body["alerts_shown"]) == ("rule-v1", 2, 2)


def test_month_with_unscored_markets_only(seeded: TestClient) -> None:
    body = get(seeded, "/alerts?month=2026-08")
    assert (body["alerts"], body["k"], body["not_scored_count"]) == ([], 2, 2)
    assert [m["market_name"] for m in body["not_scored"]] == ["Ahero", "Kibuye"]


@pytest.mark.parametrize("query", ["month=2026-01", "month=2026-09&model_version_id=stub-a"])
def test_month_not_scored(seeded: TestClient, query: str) -> None:
    assert error(seeded, f"/alerts?{query}") == (404, "month_not_scored")


@pytest.mark.parametrize("route", ["/alerts", "/accuracy", "/evaluation"])
@pytest.mark.parametrize("version", ["nothing", "", "rule-v1%00"])
def test_unknown_model_version(seeded: TestClient, route: str, version: str) -> None:
    found = error(seeded, f"{route}?model_version_id={version}")
    assert found == (404, "model_version_not_found")


# --- accuracy ---


def test_accuracy_has_all_four_statuses(seeded: TestClient) -> None:
    body = get(seeded, "/accuracy?window=6")
    rows = body.pop("rows")
    assert body == {
        "window": 6,
        "first_month": "2026-01",
        "last_matured_month": "2026-06",
        "latest_month": "2026-09",
        "counts": {"alerts": 11, "spike": 2, "no_spike": 3, "pending": 5, "no_data": 1},
    }
    assert [(r["month"], r["rank"], r["market_id"], r["status"]) for r in rows] == [
        ("2026-09", 1, 6, "pending"),
        ("2026-09", 2, 5, "pending"),
        ("2026-09", 3, 4, "pending"),
        ("2026-09", 4, 3, "pending"),
        ("2026-09", 5, 2, "pending"),
        ("2026-06", 1, 2, "spike"),
        ("2026-06", 2, 1, "no_spike"),
        ("2026-06", 3, 3, "no_data"),
        ("2026-03", 1, 3, "spike"),
        ("2026-03", 2, 1, "no_spike"),
        ("2026-03", 3, 2, "no_spike"),
    ]
    for row in rows:
        assert (row["resolved_at"] is None) == (row["status"] == "pending")
        assert row["replayed"] == (row["month"] != "2026-09")
    assert (rows[0]["market_name"], rows[0]["score"], rows[0]["source"]) == ("Lodwar", 0.9, "model")


def test_accuracy_default_window_is_12(seeded: TestClient) -> None:
    body = get(seeded, "/accuracy")
    assert (body["window"], body["first_month"]) == (12, "2025-07")
    assert body["rows"][-1]["month"] == "2025-12"
    assert body["counts"]["alerts"] == len(body["rows"]) == 13


def test_accuracy_of_the_rule(seeded: TestClient) -> None:
    body = get(seeded, "/accuracy?window=6&model_version_id=rule-v1")
    assert {row["source"] for row in body["rows"]} == {"rule"}
    # 2026-09 has six ranks and K = 5
    assert body["counts"] == {"alerts": 12, "spike": 3, "no_spike": 3, "pending": 5, "no_data": 1}


def test_accuracy_before_any_month_is_matured(client: TestClient, db: psycopg.Connection) -> None:
    seed(db)
    for table in ("predictions", "unscored_markets"):
        db.execute(f"DELETE FROM {table} WHERE month <= '2026-06'")
    body = get(client, "/accuracy")
    assert (body["first_month"], body["last_matured_month"]) == (None, None)
    assert body["latest_month"] == "2026-09"
    assert body["counts"]["alerts"] == body["counts"]["pending"] == 5


# --- evaluation, data health, versions and runs ---


def test_evaluation_defaults_to_the_active_version(seeded: TestClient) -> None:
    body = get(seeded, "/evaluation")
    assert body["model_version_id"] == "rule-v1"
    assert len(body["results"]) == 5
    label = "matured_12m_to_2026-06"
    assert {"window_label": label, "metric": "brier", "value": None} in body["results"]
    assert get(seeded, "/evaluation?model_version_id=stub-a")["results"] == [
        {"window_label": "matured_6m_to_2026-06", "metric": "precision_at_k", "value": 0.1}
    ]
    assert get(seeded, "/evaluation?model_version_id=stub-b")["results"] == []


def test_data_health_is_oldest_first(seeded: TestClient) -> None:
    names = ["month", "markets_reporting", "k", "fallback_count", "fallback_rate"]
    names += ["missing_lag_count", "not_scored_count"]
    assert get(seeded, "/data-health")["months"] == [
        dict(zip(names, ["2026-06", 4, 4, 1, 0.25, 2, 0], strict=True)),
        dict(zip(names, ["2026-09", 8, 5, 2, 0.25, 3, 1], strict=True)),
    ]


def test_model_versions_are_newest_first(seeded: TestClient) -> None:
    versions = get(seeded, "/model-versions")["model_versions"]
    assert [v["model_version_id"] for v in versions] == ["stub-b", "stub-a", "rule-v1"]
    # stub-a has a 6 month window only
    assert versions[0]["metrics"] == versions[1]["metrics"] == []
    label = "matured_12m_to_2026-06"
    assert versions[2]["metrics"] == [
        {"window_label": label, "metric": "brier", "value": None},
        {"window_label": label, "metric": "precision_at_k", "value": 0.5},
    ]


def test_pipeline_runs_are_newest_first(seeded: TestClient) -> None:
    runs = get(seeded, "/pipeline-runs")["pipeline_runs"]
    ids = [run["pipeline_run_id"] for run in runs]
    assert len(ids) == 9 and ids == sorted(ids, reverse=True)
    assert (runs[0]["month"], runs[0]["step"], runs[0]["trigger"]) == ("2026-09", "score", "manual")
    assert get(seeded, "/pipeline-runs?limit=2")["pipeline_runs"] == runs[:2]


# --- the empty database, and errors of every route ---


def test_empty_database(client: TestClient) -> None:
    assert get(client, "/markets") == {"markets": []}
    assert error(client, "/markets/1/prices") == (404, "market_not_found")
    assert error(client, "/alerts") == (404, "month_not_scored")
    assert error(client, "/alerts?model_version_id=rule-v1") == (404, "month_not_scored")
    assert get(client, "/accuracy") == {
        "window": 12,
        "first_month": None,
        "last_matured_month": None,
        "latest_month": None,
        "counts": {"alerts": 0, "spike": 0, "no_spike": 0, "pending": 0, "no_data": 0},
        "rows": [],
    }
    assert get(client, "/evaluation") == {"model_version_id": "rule-v1", "results": []}
    assert get(client, "/data-health") == {"months": []}
    (version,) = get(client, "/model-versions")["model_versions"]
    assert (version["model_version_id"], version["metrics"]) == ("rule-v1", [])
    assert get(client, "/pipeline-runs") == {"pipeline_runs": []}


@pytest.mark.parametrize("path", GET_ROUTES)
def test_unexpected_error(path: str) -> None:
    app.dependency_overrides[get_connection] = lambda: None
    try:
        assert error(TestClient(app), path) == (500, "internal_error")
    finally:
        app.dependency_overrides.clear()
