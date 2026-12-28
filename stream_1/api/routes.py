"""The routes of contract 5. All except health are scaffolds that return not_implemented."""

from collections.abc import Iterator
from typing import Annotated, Any, NoReturn

import psycopg
from fastapi import APIRouter, Depends, Path, Query, Security
from fastapi.security import APIKeyHeader
from pydantic import BaseModel

from stream_1.api.errors import ApiError, error_responses
from stream_1.api.models import (
    AccuracyResponse,
    AlertsResponse,
    DataHealthResponse,
    EvaluationResponse,
    HealthResponse,
    MarketPricesResponse,
    MarketsResponse,
    ModelVersion,
    ModelVersionsResponse,
    Month,
    PipelineRunsResponse,
    RetrainRequest,
    RetrainResponse,
)
from stream_1.common.db import connect

router = APIRouter(prefix="/api/v1")

# Declared as a security scheme, so the spec marks the header as needed for admin calls.
# auto_error is off because the contract's own codes are used instead.
admin_key = APIKeyHeader(
    name="X-Admin-Key", auto_error=False, description="Compared with ADMIN_API_KEY"
)

ModelVersionQuery = Annotated[str | None, Query(description="A model version, such as rule-v1")]


def _spec(model: type[BaseModel], *codes: str, status: int = 200) -> dict[str, Any]:
    """Response model and error codes of a route, as arguments for its decorator."""
    return {
        "response_model": model,
        "status_code": status,
        "responses": error_responses(*codes, "internal_error", "database_unavailable"),
    }


def _scaffold(model: type[BaseModel], *codes: str, status: int = 200) -> dict[str, Any]:
    """Like _spec, for a route that is not implemented yet."""
    return _spec(model, *codes, "not_implemented", status=status)


def _not_implemented() -> NoReturn:
    raise ApiError("not_implemented")


def get_connection() -> Iterator[psycopg.Connection]:
    """A database connection for one request."""
    with connect() as conn:
        yield conn


@router.get("/health", **_spec(HealthResponse))
def health(conn: Annotated[psycopg.Connection, Depends(get_connection)]) -> HealthResponse:
    """Report the state of the API and the database."""
    row = conn.execute(
        "SELECT (SELECT max(month) FROM prices_monthly),"
        " (SELECT model_version_id FROM model_versions WHERE status = 'active')"
    ).fetchone()
    return HealthResponse(
        status="ok", database="ok", latest_data_month=row[0], active_model_version_id=row[1]
    )


@router.get("/markets", **_scaffold(MarketsResponse))
def markets() -> Any:
    """List the markets, sorted by name."""
    _not_implemented()


@router.get(
    "/markets/{market_id}/prices",
    **_scaffold(MarketPricesResponse, "market_not_found", "invalid_request"),
)
def market_prices(market_id: int) -> Any:
    """One market's price for every calendar month; null where there is no price."""
    _not_implemented()


@router.get(
    "/alerts",
    **_scaffold(AlertsResponse, "month_not_scored", "model_version_not_found", "invalid_request"),
)
def alerts(
    month: Annotated[Month | None, Query(description="Default: the newest scored month")] = None,
    model_version_id: ModelVersionQuery = None,
) -> Any:
    """The ranked alerts of one month, and the markets that could not be scored."""
    _not_implemented()


@router.get(
    "/accuracy", **_scaffold(AccuracyResponse, "model_version_not_found", "invalid_request")
)
def accuracy(
    window: Annotated[int, Query(ge=6, le=12, description="Matured months to cover")] = 12,
    model_version_id: ModelVersionQuery = None,
) -> Any:
    """Past alerts compared with what happened, newest month first."""
    _not_implemented()


@router.get(
    "/evaluation", **_scaffold(EvaluationResponse, "model_version_not_found", "invalid_request")
)
def evaluation(model_version_id: ModelVersionQuery = None) -> Any:
    """Stored metrics of a model version; by default the active one."""
    _not_implemented()


@router.get("/data-health", **_scaffold(DataHealthResponse))
def data_health() -> Any:
    """Reporting and missing-data counts for each month, oldest first."""
    _not_implemented()


@router.get("/model-versions", **_scaffold(ModelVersionsResponse))
def model_versions() -> Any:
    """All model versions, newest first."""
    _not_implemented()


@router.get("/pipeline-runs", **_scaffold(PipelineRunsResponse, "invalid_request"))
def pipeline_runs(limit: Annotated[int, Query(ge=1, le=200)] = 50) -> Any:
    """The newest pipeline runs, newest first."""
    _not_implemented()


@router.post(
    "/admin/retrain",
    dependencies=[Security(admin_key)],
    **_scaffold(
        RetrainResponse,
        "unauthorized",
        "train_in_progress",
        "invalid_request",
        "admin_disabled",
        status=202,
    ),
)
def retrain(body: RetrainRequest | None = None) -> Any:
    """Train a candidate model in the background."""
    _not_implemented()


@router.post(
    "/admin/promote/{model_version_id}",
    dependencies=[Security(admin_key)],
    **_scaffold(
        ModelVersion,
        "unauthorized",
        "model_version_not_found",
        "already_active",
        "invalid_request",
        "admin_disabled",
    ),
)
def promote(
    model_version_id: Annotated[str, Path(description="The version to make active")],
) -> Any:
    """Make a model version active. Also used to roll back."""
    _not_implemented()
