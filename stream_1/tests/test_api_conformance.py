"""Schemathesis: generated requests against the API's own spec (docs/DEVOPS.md, section D)."""

from collections.abc import Iterator

import psycopg
import pytest
import schemathesis
from fastapi.testclient import TestClient
from hypothesis import HealthCheck, settings
from schemathesis.checks import not_a_server_error
from schemathesis.specs.openapi.checks import (
    content_type_conformance,
    response_schema_conformance,
    status_code_conformance,
)

from stream_1.api.main import app
from stream_1.tests.api_seed import seed

schema = schemathesis.openapi.from_asgi("/openapi.json", app)
SPEC_CHECKS = [status_code_conformance, content_type_conformance, response_schema_conformance]
conformance = settings(
    max_examples=25, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture]
)


@pytest.fixture
def seeded(client: TestClient, db: psycopg.Connection) -> Iterator[None]:
    """The app on the seeded test database."""
    seed(db)
    yield


@schema.include(method="GET").parametrize()
@conformance
def test_read_routes(case: schemathesis.Case, seeded: None) -> None:
    case.call_and_validate(checks=[not_a_server_error, *SPEC_CHECKS])


@schema.include(method="POST").parametrize()
@conformance
def test_admin_routes_without_a_key(case: schemathesis.Case, seeded: None) -> None:
    """The admin routes are scaffolds: their declared 503 not_implemented is the only 5xx allowed.

    Move them to the full four checks when they are built.
    """
    response = case.call_and_validate(checks=SPEC_CHECKS)
    if response.status_code >= 500:
        assert response.json()["error"]["code"] == "not_implemented"
