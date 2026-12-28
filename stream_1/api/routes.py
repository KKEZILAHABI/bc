"""The routes of contract 5."""

from collections.abc import Iterator
from typing import Annotated, Any

import psycopg
from fastapi import APIRouter, BackgroundTasks, Depends, Path, Query
from pydantic import BaseModel

from stream_1.api import admin, queries
from stream_1.api.errors import error_responses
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

ModelVersionQuery = Annotated[str | None, Query(description="A model version, such as rule-v1")]


def _spec(model: type[BaseModel], *codes: str, status: int = 200) -> dict[str, Any]:
    """Response model and error codes of a route, as arguments for its decorator."""
    return {
        "response_model": model,
        "status_code": status,
        "responses": error_responses(*codes, "internal_error", "database_unavailable"),
    }


def _with_reserved(model: type[BaseModel], *codes: str, status: int = 200) -> dict[str, Any]:
    """Like _spec, with not_implemented declared too: reserved in contract 5, never returned."""
    return _spec(model, *codes, "not_implemented", status=status)


def get_connection() -> Iterator[psycopg.Connection]:
    """A database connection for one request."""
    with connect() as conn:
        yield conn


Connection = Annotated[psycopg.Connection, Depends(get_connection)]


@router.get("/health", **_spec(HealthResponse))
def health(conn: Connection) -> HealthResponse:
    """Report the state of the API and the database."""
    return queries.read_health(conn)


@router.get("/markets", **_with_reserved(MarketsResponse))
def markets(conn: Connection) -> MarketsResponse:
    """List the markets, sorted by name."""
    return MarketsResponse(markets=queries.read_markets(conn))


@router.get(
    "/markets/{market_id}/prices",
    **_with_reserved(MarketPricesResponse, "market_not_found", "invalid_request"),
)
def market_prices(conn: Connection, market_id: int) -> MarketPricesResponse:
    """One market's price for every calendar month; null where there is no price."""
    return queries.read_market_prices(conn, market_id)


@router.get(
    "/alerts",
    **_with_reserved(
        AlertsResponse, "month_not_scored", "model_version_not_found", "invalid_request"
    ),
)
def alerts(
    conn: Connection,
    month: Annotated[Month | None, Query(description="Default: the newest scored month")] = None,
    model_version_id: ModelVersionQuery = None,
) -> AlertsResponse:
    """The ranked alerts of one month, and the markets that could not be scored."""
    return queries.read_alerts(conn, month, model_version_id)


@router.get(
    "/accuracy", **_with_reserved(AccuracyResponse, "model_version_not_found", "invalid_request")
)
def accuracy(
    conn: Connection,
    window: Annotated[int, Query(ge=6, le=12, description="Matured months to cover")] = 12,
    model_version_id: ModelVersionQuery = None,
) -> AccuracyResponse:
    """Past alerts compared with what happened, newest month first."""
    return queries.read_accuracy(conn, window, model_version_id)


@router.get(
    "/evaluation",
    **_with_reserved(EvaluationResponse, "model_version_not_found", "invalid_request"),
)
def evaluation(conn: Connection, model_version_id: ModelVersionQuery = None) -> EvaluationResponse:
    """Stored metrics of a model version; by default the active one."""
    return queries.read_evaluation(conn, model_version_id)


@router.get("/data-health", **_with_reserved(DataHealthResponse))
def data_health(conn: Connection) -> DataHealthResponse:
    """Reporting and missing-data counts for each month, oldest first."""
    return DataHealthResponse(months=queries.read_data_health(conn))


@router.get("/model-versions", **_with_reserved(ModelVersionsResponse))
def model_versions(conn: Connection) -> ModelVersionsResponse:
    """All model versions, newest first."""
    return ModelVersionsResponse(model_versions=queries.read_model_versions(conn))


@router.get("/pipeline-runs", **_with_reserved(PipelineRunsResponse, "invalid_request"))
def pipeline_runs(
    conn: Connection, limit: Annotated[int, Query(ge=1, le=200)] = 50
) -> PipelineRunsResponse:
    """The newest pipeline runs, newest first."""
    return PipelineRunsResponse(pipeline_runs=queries.read_pipeline_runs(conn, limit))


@router.post(
    "/admin/retrain",
    dependencies=[Depends(admin.require_admin_key)],
    **_with_reserved(
        RetrainResponse,
        "unauthorized",
        "train_in_progress",
        "invalid_request",
        "admin_disabled",
        status=202,
    ),
)
def retrain(background: BackgroundTasks, body: RetrainRequest | None = None) -> RetrainResponse:
    """Train a candidate model in the background."""
    run, month = admin.start_retrain(body.month if body else None)
    background.add_task(admin.finish_retrain, run, month)
    return RetrainResponse(pipeline_run_id=run.pipeline_run_id, month=month, status="running")


@router.post(
    "/admin/promote/{model_version_id}",
    dependencies=[Depends(admin.require_admin_key)],
    **_with_reserved(
        ModelVersion,
        "unauthorized",
        "model_version_not_found",
        "already_active",
        "invalid_request",
        "admin_disabled",
    ),
)
def promote(
    conn: Connection,
    model_version_id: Annotated[str, Path(description="The version to make active")],
) -> ModelVersion:
    """Make a model version active. Also used to roll back."""
    return admin.promote_version(conn, model_version_id)
