"""The admin routes with a key. They commit, so they use pipeline_url and not the client fixture."""

import logging
import threading
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from stream_1.api import admin
from stream_1.api.main import app
from stream_1.common.db import connect
from stream_1.common.settings import get_settings
from stream_1.pipeline import versions
from stream_1.tests.pipeline_helpers import (
    add_prices,
    add_version,
    query,
    runs,
    snapshot,
    varied_prices,
)

RETRAIN = "/api/v1/admin/retrain"
PROMOTE = "/api/v1/admin/promote/"
NEWEST = "2025-12"  # the last month of varied_prices()


@pytest.fixture
def admin_client(
    pipeline_url: str, admin_api_key: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[TestClient]:
    """The API with the right key, on committed prices. Artifacts go to a temporary folder."""
    monkeypatch.setattr(versions, "MODELS_DIR", tmp_path)
    add_prices(pipeline_url, varied_prices())
    with TestClient(app, headers={"X-Admin-Key": admin_api_key}) as client:
        yield client


def _statuses(url: str) -> dict[str, str]:
    return dict(query(url, "SELECT model_version_id, status FROM model_versions"))


def _add_running(url: str, minutes_ago: int, step: str = "train") -> None:
    with connect(url) as conn:
        conn.execute(
            "INSERT INTO pipeline_runs (month, step, trigger, started_at, status)"
            " VALUES ('2025-06', %s, 'manual', now() - make_interval(mins => %s), 'running')",
            (step, minutes_ago),
        )


# --- the key ---


@pytest.mark.parametrize("path", [RETRAIN, PROMOTE + "stub-a"])
@pytest.mark.parametrize("key", [None, "", "wrong", "test-admin-key2", "clé".encode()])
def test_no_key_or_a_wrong_key(
    pipeline_url: str, admin_api_key: str, path: str, key: str | bytes | None
) -> None:
    add_version(pipeline_url, "stub-a", "stub", "2024-01..2024-10")
    before = snapshot(pipeline_url)
    response = TestClient(app).post(path, headers={} if key is None else {"X-Admin-Key": key})
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"
    assert snapshot(pipeline_url) == before
    assert runs(pipeline_url) == []


@pytest.mark.parametrize("path", [RETRAIN, PROMOTE + "stub-a"])
@pytest.mark.parametrize("key", [None, "", "anything"])
def test_empty_admin_api_key_disables_admin_calls(
    pipeline_url: str, monkeypatch: pytest.MonkeyPatch, path: str, key: str | None
) -> None:
    monkeypatch.setenv("ADMIN_API_KEY", "")
    get_settings.cache_clear()
    response = TestClient(app).post(path, headers={} if key is None else {"X-Admin-Key": key})
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "admin_disabled"
    assert runs(pipeline_url) == []


def test_a_key_with_an_accent_works(
    admin_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ADMIN_API_KEY", "clé")
    get_settings.cache_clear()
    response = admin_client.post(PROMOTE + "nope", headers={"X-Admin-Key": "clé".encode()})
    assert response.status_code == 404


def test_the_key_is_never_logged(
    admin_client: TestClient,
    admin_api_key: str,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    capfd: pytest.CaptureFixture[str],
) -> None:
    def fail(*_: object, **__: object) -> None:
        raise ValueError("broken")

    caplog.set_level(logging.DEBUG)
    admin_client.post(RETRAIN)
    admin_client.post(RETRAIN, headers={"X-Admin-Key": "wrong-secret"})
    monkeypatch.setattr(admin, "train", fail)
    admin_client.post(RETRAIN)
    monkeypatch.setattr(admin, "promote_version", fail)
    assert admin_client.post(PROMOTE + "rule-v1").status_code == 500
    assert "broken" in caplog.text
    printed = capfd.readouterr()
    for key in (admin_api_key, "wrong-secret"):
        assert key not in caplog.text + printed.out + printed.err


# --- retrain ---


@pytest.mark.parametrize(
    ("body", "month"),
    [(None, NEWEST), ({}, NEWEST), ({"month": None}, NEWEST), ({"month": "2025-01"}, "2025-01")],
)
def test_retrain_registers_a_candidate(
    admin_client: TestClient, pipeline_url: str, body: dict[str, str | None] | None, month: str
) -> None:
    response = admin_client.post(RETRAIN, json=body)
    assert response.status_code == 202
    run_id = query(pipeline_url, "SELECT pipeline_run_id FROM pipeline_runs")[0][0]
    assert response.json() == {"pipeline_run_id": run_id, "month": month, "status": "running"}
    assert runs(pipeline_url) == [(month, "train", "api", "success")]
    statuses = _statuses(pipeline_url)
    assert statuses.pop("rule-v1") == "active"
    assert list(statuses.values()) == ["candidate"]
    assert next(iter(statuses)).startswith(f"stub-{month}-")


def test_retrain_twice_ends_as_skipped(admin_client: TestClient, pipeline_url: str) -> None:
    for _ in range(2):
        assert admin_client.post(RETRAIN).status_code == 202
    assert [run[3] for run in runs(pipeline_url)] == ["success", "skipped"]
    assert len(_statuses(pipeline_url)) == 2


def test_retrain_for_a_month_without_prices_is_skipped(
    admin_client: TestClient, pipeline_url: str
) -> None:
    assert admin_client.post(RETRAIN, json={"month": "2027-01"}).status_code == 202
    assert runs(pipeline_url) == [("2027-01", "train", "api", "skipped")]
    assert _statuses(pipeline_url) == {"rule-v1": "active"}


def test_failed_retrain_finishes_its_row(admin_client: TestClient, pipeline_url: str) -> None:
    # No month up to 2023-10 has a price, so there is nothing to train on
    assert admin_client.post(RETRAIN, json={"month": "2024-01"}).status_code == 202
    assert runs(pipeline_url) == [("2024-01", "train", "api", "failed")]
    error, finished = query(pipeline_url, "SELECT error, finished_at FROM pipeline_runs")[0]
    assert error.startswith("TrainError: no labelled rows")
    assert finished is not None
    assert _statuses(pipeline_url) == {"rule-v1": "active"}


def test_retrain_without_any_price(pipeline_url: str, admin_api_key: str) -> None:
    response = TestClient(app).post(RETRAIN, headers={"X-Admin-Key": admin_api_key})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_request"
    assert runs(pipeline_url) == []


def test_second_retrain_while_one_is_running(
    admin_client: TestClient, pipeline_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The first training is held until the second call has been refused."""
    started, release = threading.Event(), threading.Event()
    real_train = admin.train

    def slow_train(*args: object, **kwargs: object) -> object:
        started.set()
        assert release.wait(30)
        return real_train(*args, **kwargs)

    monkeypatch.setattr(admin, "train", slow_train)
    with ThreadPoolExecutor(1) as pool:
        first = pool.submit(admin_client.post, RETRAIN)
        try:
            assert started.wait(30)
            second = admin_client.post(RETRAIN)
        finally:
            release.set()
        assert first.result().status_code == 202
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "train_in_progress"
    assert runs(pipeline_url) == [(NEWEST, "train", "api", "success")]


def test_simultaneous_retrains_start_one(
    admin_client: TestClient, pipeline_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(admin, "train", lambda *_, **__: None)  # the row stays running
    with ThreadPoolExecutor(5) as pool:
        calls = [pool.submit(admin_client.post, RETRAIN) for _ in range(5)]
        codes = sorted(call.result().status_code for call in calls)
    assert codes == [202, 409, 409, 409, 409]
    assert len(runs(pipeline_url)) == 1


@pytest.mark.parametrize(
    ("minutes_ago", "step", "status"),
    [(29, "train", 409), (31, "train", 202), (1, "score", 202)],
)
def test_only_a_recent_training_run_blocks(
    admin_client: TestClient, pipeline_url: str, minutes_ago: int, step: str, status: int
) -> None:
    _add_running(pipeline_url, minutes_ago, step)
    assert admin_client.post(RETRAIN).status_code == status
    assert len(runs(pipeline_url)) == (1 if status == 409 else 2)


# --- promote ---


def test_promote_and_roll_back(admin_client: TestClient, pipeline_url: str) -> None:
    add_version(pipeline_url, "stub-a", "stub", "2024-01..2024-10")
    with connect(pipeline_url) as conn:
        conn.execute(
            "INSERT INTO evaluation_results"
            " VALUES ('stub-a', 'matured_12m_to_2025-09', 'precision_at_k', 0.5)"
        )
    response = admin_client.post(PROMOTE + "stub-a")
    assert response.status_code == 200
    body = response.json()
    assert (body["model_version_id"], body["status"]) == ("stub-a", "active")
    assert body["metrics"] == [
        {"window_label": "matured_12m_to_2025-09", "metric": "precision_at_k", "value": 0.5}
    ]
    assert body in admin_client.get("/api/v1/model-versions").json()["model_versions"]
    assert _statuses(pipeline_url) == {"rule-v1": "retired", "stub-a": "active"}

    response = admin_client.post(PROMOTE + "rule-v1")
    assert response.status_code == 200
    assert response.json()["status"] == "active"
    assert _statuses(pipeline_url) == {"rule-v1": "active", "stub-a": "retired"}


@pytest.mark.parametrize(
    ("version", "status", "code"),
    [
        ("nope", 404, "model_version_not_found"),
        ("a%00b", 404, "model_version_not_found"),
        ("rule-v1", 409, "already_active"),
    ],
)
def test_refused_promotions_change_nothing(
    admin_client: TestClient, pipeline_url: str, version: str, status: int, code: str
) -> None:
    before = snapshot(pipeline_url)
    response = admin_client.post(PROMOTE + version)
    assert response.status_code == status
    assert response.json()["error"]["code"] == code
    assert snapshot(pipeline_url) == before
