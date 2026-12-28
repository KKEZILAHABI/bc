"""The API's routes, errors, examples and exported spec against contract 5."""

import json
from collections.abc import Iterator
from typing import Any

import httpx
import psycopg
import pytest
from fastapi.testclient import TestClient

from stream_1.api import models
from stream_1.api.export import OPENAPI_FILE, openapi_text
from stream_1.api.main import app, create_app
from stream_1.api.routes import get_connection
from stream_1.common.settings import get_settings

ORIGIN = "http://localhost:5180"
MOCK_URL = "http://mock:4010/api/v1"

# (method, path) -> success status, declared error codes, as in contract 5.
# internal_error, database_unavailable and not_implemented are added in expected_codes.
CONTRACT: dict[tuple[str, str], tuple[str, set[str]]] = {
    ("get", "/health"): ("200", set()),
    ("get", "/markets"): ("200", set()),
    ("get", "/markets/{market_id}/prices"): ("200", {"market_not_found", "invalid_request"}),
    ("get", "/alerts"): (
        "200",
        {"month_not_scored", "model_version_not_found", "invalid_request"},
    ),
    ("get", "/accuracy"): ("200", {"model_version_not_found", "invalid_request"}),
    ("get", "/evaluation"): ("200", {"model_version_not_found", "invalid_request"}),
    ("get", "/data-health"): ("200", set()),
    ("get", "/model-versions"): ("200", set()),
    ("get", "/pipeline-runs"): ("200", {"invalid_request"}),
    ("post", "/admin/retrain"): (
        "202",
        {"unauthorized", "train_in_progress", "invalid_request", "admin_disabled"},
    ),
    ("post", "/admin/promote/{model_version_id}"): (
        "200",
        {
            "unauthorized",
            "model_version_not_found",
            "already_active",
            "invalid_request",
            "admin_disabled",
        },
    ),
}
RESPONSE_MODELS = [
    models.HealthResponse,
    models.MarketsResponse,
    models.MarketPricesResponse,
    models.AlertsResponse,
    models.AccuracyResponse,
    models.EvaluationResponse,
    models.DataHealthResponse,
    models.ModelVersion,
    models.ModelVersionsResponse,
    models.PipelineRunsResponse,
    models.RetrainResponse,
]


def expected_codes(path: str, codes: set[str]) -> set[str]:
    """Add the codes that every route shares."""
    shared = {"internal_error", "database_unavailable"}
    return codes | shared | (set() if path == "/health" else {"not_implemented"})


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def spec() -> dict[str, Any]:
    return json.loads(OPENAPI_FILE.read_text(encoding="utf-8"))


@pytest.fixture
def test_connection(db: psycopg.Connection) -> Iterator[psycopg.Connection]:
    """Make the app use the test database."""
    app.dependency_overrides[get_connection] = lambda: db
    yield db
    app.dependency_overrides.clear()


def assert_error(response: httpx.Response, status: int, code: str) -> None:
    assert response.status_code == status
    body = response.json()
    assert set(body) == {"error"}
    assert set(body["error"]) == {"code", "message"}
    assert body["error"]["code"] == code
    assert body["error"]["message"]


# --- the spec ---


def test_committed_spec_equals_fresh_export() -> None:
    assert OPENAPI_FILE.read_text(encoding="utf-8") == openapi_text()


def test_spec_has_exactly_the_contract_routes(spec: dict[str, Any]) -> None:
    found = {(method, path) for path, item in spec["paths"].items() for method in item}
    assert found == {(method, "/api/v1" + path) for method, path in CONTRACT}


@pytest.mark.parametrize(("method", "path"), CONTRACT)
def test_every_response_is_declared_with_an_example(
    spec: dict[str, Any], method: str, path: str
) -> None:
    success, codes = CONTRACT[method, path]
    responses = spec["paths"]["/api/v1" + path][method]["responses"]
    content = responses.pop(success)["content"]["application/json"]
    name = content["schema"]["$ref"].rsplit("/", 1)[-1]
    # Equal to the model's example, so explicit nulls are kept
    assert content["example"] == models.example_of(getattr(models, name))
    assert spec["components"]["schemas"][name]["examples"] == [content["example"]]
    declared = set()
    for status, response in responses.items():
        content = response["content"]["application/json"]
        assert content["schema"] == {"$ref": "#/components/schemas/ErrorResponse"}
        assert content["examples"], status
        for code, example in content["examples"].items():
            assert example["value"]["error"]["code"] == code
            models.ErrorResponse.model_validate(example["value"])
            declared.add(code)
    assert declared == expected_codes(path, codes)


@pytest.mark.parametrize("model", RESPONSE_MODELS)
def test_examples_match_their_models(model: type[models.BaseModel]) -> None:
    example = models.example_of(model)
    assert model.model_validate(example).model_dump(mode="json") == example


def test_examples_agree_with_their_own_counts() -> None:
    alerts = models.example_of(models.AlertsResponse)
    assert alerts["alerts_shown"] == len(alerts["alerts"])
    assert alerts["not_scored_count"] == len(alerts["not_scored"])
    accuracy = models.example_of(models.AccuracyResponse)
    statuses = [row["status"] for row in accuracy["rows"]]
    counts = dict(accuracy["counts"])
    assert counts.pop("alerts") == len(statuses)
    assert counts == {status: statuses.count(status) for status in counts}


# --- the routes ---


@pytest.mark.parametrize(("method", "path"), [key for key in CONTRACT if key[1] != "/health"])
def test_routes_are_not_implemented_yet(client: TestClient, method: str, path: str) -> None:
    url = path.format(market_id=5671, model_version_id="rule-v1")
    assert_error(client.request(method, "/api/v1" + url), 503, "not_implemented")


def test_health_with_an_empty_database(
    client: TestClient, test_connection: psycopg.Connection
) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "database": "ok",
        "latest_data_month": None,
        "active_model_version_id": "rule-v1",
    }


def test_health_reports_the_newest_month(
    client: TestClient, test_connection: psycopg.Connection
) -> None:
    test_connection.execute(
        "INSERT INTO markets (market_id, name, latitude, longitude)"
        " VALUES (5671, 'Kibuye (Kisumu)', -0.09, 34.77)"
    )
    test_connection.execute(
        "INSERT INTO prices_monthly (market_id, month, price_kes_per_kg)"
        " VALUES (5671, '2026-08', 45.2), (5671, '2026-09', 48.9)"
    )
    assert client.get("/api/v1/health").json()["latest_data_month"] == "2026-09"


def test_health_when_the_database_is_down(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql://nobody:nothing@127.0.0.1:1/none")
    get_settings.cache_clear()
    try:
        assert_error(client.get("/api/v1/health"), 503, "database_unavailable")
    finally:
        get_settings.cache_clear()


# --- the errors ---


@pytest.mark.parametrize(
    "url",
    [
        "/markets/kibuye/prices",
        "/alerts?month=2026-13",
        "/alerts?month=2026-9",
        "/accuracy?window=5",
        "/accuracy?window=13",
        "/pipeline-runs?limit=0",
        "/pipeline-runs?limit=201",
    ],
)
def test_bad_parameters(client: TestClient, url: str) -> None:
    assert_error(client.get("/api/v1" + url), 422, "invalid_request")


@pytest.mark.parametrize("body", ['{"month": "September"}', "{not json"])
def test_bad_body(client: TestClient, body: str) -> None:
    headers = {"Content-Type": "application/json"}
    response = client.post("/api/v1/admin/retrain", content=body, headers=headers)
    assert_error(response, 422, "invalid_request")


def test_unknown_url(client: TestClient) -> None:
    assert_error(client.get("/api/v1/nothing"), 404, "not_found")
    assert_error(client.get("/nothing"), 404, "not_found")


def test_wrong_method(client: TestClient) -> None:
    response = client.post("/api/v1/alerts")
    assert_error(response, 405, "method_not_allowed")
    assert response.headers["allow"] == "GET"


def test_unknown_error_hides_its_details_and_is_logged(caplog: pytest.LogCaptureFixture) -> None:
    broken = create_app(ORIGIN)

    @broken.get("/broken")
    def fail() -> None:
        raise ValueError("secret detail")

    response = TestClient(broken).get("/broken", headers={"Origin": ORIGIN})
    assert_error(response, 500, "internal_error")
    assert "secret detail" not in response.text
    assert "secret detail" in caplog.text
    # Without this header a browser could not read the error
    assert response.headers["access-control-allow-origin"] == ORIGIN


# --- CORS ---


def test_only_listed_origins_are_allowed() -> None:
    client = TestClient(create_app(f"{ORIGIN}, http://localhost:5173"))
    header = "access-control-allow-origin"
    for origin in (ORIGIN, "http://localhost:5173"):
        response = client.get("/api/v1/markets", headers={"Origin": origin})
        assert response.headers[header] == origin
    other = client.get("/api/v1/markets", headers={"Origin": "http://example.com"})
    assert header not in other.headers


# --- the mock ---


@pytest.mark.parametrize(
    ("path", "model"),
    [
        ("/alerts", models.AlertsResponse),
        ("/accuracy", models.AccuracyResponse),
        ("/evaluation", models.EvaluationResponse),
    ],
)
def test_mock_returns_the_example(path: str, model: type[models.BaseModel]) -> None:
    """Needs the mock service: docker compose --profile mock up -d mock."""
    try:
        response = httpx.get(MOCK_URL + path, timeout=10)
    except httpx.ConnectError:
        pytest.skip("the mock profile is not running")
    assert response.status_code == 200
    assert response.json() == models.example_of(model)
