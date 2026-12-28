"""The routes of contract 5. The admin routes are scaffolds that return not_implemented."""

from collections.abc import Iterator
from typing import Annotated, Any, NoReturn

import psycopg
from fastapi import APIRouter, Depends, Path, Query, Security
from fastapi.security import APIKeyHeader
from pydantic import BaseModel

from stream_1.api import queries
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
    """Like _spec, with not_implemented declared too.

    The GET routes no longer return it, but the frozen v1.0 spec declares it.
    """
    return _spec(model, *codes, "not_implemented", status=status)


def _not_implemented() -> NoReturn:
    raise ApiError("not_implemented")


def get_connection() -> Iterator[psycopg.Connection]:
    """A database connection for one request."""
    with connect() as conn:
        yield conn


Connection = Annotated[psycopg.Connection, Depends(get_connection)]


@router.get("/health", **_spec(HealthResponse))
def health(conn: Connection) -> HealthResponse:
    """Report the state of the API and the database."""
    return queries.read_health(conn)


@router.get("/markets", **_scaffold(MarketsResponse))
def markets(conn: Connection) -> MarketsResponse:
    """List the markets, sorted by name."""
    return MarketsResponse(markets=queries.read_markets(conn))


@router.get(
    "/markets/{market_id}/prices",
    **_scaffold(MarketPricesResponse, "market_not_found", "invalid_request"),
)
def market_prices(conn: Connection, market_id: int) -> MarketPricesResponse:
    """One market's price for every calendar month; null where there is no price."""
    return queries.read_market_prices(conn, market_id)


@router.get(
    "/alerts",
    **_scaffold(AlertsResponse, "month_not_scored", "model_version_not_found", "invalid_request"),
)
def alerts(
    conn: Connection,
    month: Annotated[Month | None, Query(description="Default: the newest scored month")] = None,
    model_version_id: ModelVersionQuery = None,
) -> AlertsResponse:
    """The ranked alerts of one month, and the markets that could not be scored."""
    return queries.read_alerts(conn, month, model_version_id)


@router.get(
    "/accuracy", **_scaffold(AccuracyResponse, "model_version_not_found", "invalid_request")
)
def accuracy(
    conn: Connection,
    window: Annotated[int, Query(ge=6, le=12, description="Matured months to cover")] = 12,
    model_version_id: ModelVersionQuery = None,
) -> AccuracyResponse:
    """Past alerts compared with what happened, newest month first."""
    return queries.read_accuracy(conn, window, model_version_id)


@router.get(
    "/evaluation", **_scaffold(EvaluationResponse, "model_version_not_found", "invalid_request")
)
def evaluation(conn: Connection, model_version_id: ModelVersionQuery = None) -> EvaluationResponse:
    """Stored metrics of a model version; by default the active one."""
    return queries.read_evaluation(conn, model_version_id)


@router.get("/data-health", **_scaffold(DataHealthResponse))
def data_health(conn: Connection) -> DataHealthResponse:
    """Reporting and missing-data counts for each month, oldest first."""
    return DataHealthResponse(months=queries.read_data_health(conn))


@router.get("/model-versions", **_scaffold(ModelVersionsResponse))
def model_versions(conn: Connection) -> ModelVersionsResponse:
    """All model versions, newest first."""
    return ModelVersionsResponse(model_versions=queries.read_model_versions(conn))


@router.get("/pipeline-runs", **_scaffold(PipelineRunsResponse, "invalid_request"))
def pipeline_runs(
    conn: Connection, limit: Annotated[int, Query(ge=1, le=200)] = 50
) -> PipelineRunsResponse:
    """The newest pipeline runs, newest first."""
    return PipelineRunsResponse(pipeline_runs=queries.read_pipeline_runs(conn, limit))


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
