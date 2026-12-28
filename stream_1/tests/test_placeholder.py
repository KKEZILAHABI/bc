"""Placeholder test, proving that pytest runs in the container."""

from fastapi.testclient import TestClient

from stream_1.api.main import app


def test_health_returns_ok() -> None:
    response = TestClient(app).get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
