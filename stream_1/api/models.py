"""Request and response models of contract 5. openapi.json is exported from them.

Each response model carries one example. The market names are real; the numbers are made up.
"""

from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field

Month = Annotated[str, Field(pattern=r"^[0-9]{4}-(0[1-9]|1[0-2])$", description="YYYY-MM")]
Score = Annotated[float, Field(ge=0, le=1, description="Risk score, not a probability")]
Rank = Annotated[int, Field(ge=1)]
Count = Annotated[int, Field(ge=0)]
ModelKind = Literal["xgboost", "rule_3m", "stub"]
Source = Literal["model", "rule"]

# The codes that routes declare. not_found and method_not_allowed belong to no route.
RouteErrorCode = Literal[
    "unauthorized",
    "market_not_found",
    "month_not_scored",
    "model_version_not_found",
    "already_active",
    "train_in_progress",
    "invalid_request",
    "internal_error",
    "database_unavailable",
    "admin_disabled",
    "not_implemented",
]

MODEL_ID = "xgb-2025-03-1a2b3c4d"
KIBUYE = {"market_id": 5671, "market_name": "Kibuye (Kisumu)"}
KONGOWEA = {"market_id": 5672, "market_name": "Kongowea (Mombasa)"}
NAIROBI = {"market_id": 5698, "market_name": "Wakulima (Nairobi)"}
NAKURU = {"market_id": 5669, "market_name": "Wakulima (Nakuru)"}


def _example(value: dict[str, Any]) -> ConfigDict:
    """Attach one example to a response model."""
    return ConfigDict(json_schema_extra={"examples": [value]})


def example_of(model: type[BaseModel]) -> dict[str, Any]:
    """Return the example that a response model carries."""
    return model.model_config["json_schema_extra"]["examples"][0]


class ErrorDetail(BaseModel):
    code: RouteErrorCode
    message: str


class ErrorResponse(BaseModel):
    error: ErrorDetail


class HealthResponse(BaseModel):
    model_config = _example(
        {
            "status": "ok",
            "database": "ok",
            "latest_data_month": "2026-09",
            "active_model_version_id": MODEL_ID,
        }
    )

    status: Literal["ok"]
    database: Literal["ok"]
    latest_data_month: Month | None
    active_model_version_id: str | None


class Market(BaseModel):
    market_id: int
    name: str
    latitude: float
    longitude: float
    first_month: Month
    last_month: Month
    months_reported: Count


class MarketsResponse(BaseModel):
    model_config = _example(
        {
            "markets": [
                {
                    "market_id": 5671,
                    "name": "Kibuye (Kisumu)",
                    "latitude": -0.09,
                    "longitude": 34.77,
                    "first_month": "2006-01",
                    "last_month": "2026-09",
                    "months_reported": 214,
                },
                {
                    "market_id": 5672,
                    "name": "Kongowea (Mombasa)",
                    "latitude": -4.06,
                    "longitude": 39.66,
                    "first_month": "2006-01",
                    "last_month": "2026-09",
                    "months_reported": 221,
                },
            ]
        }
    )

    markets: list[Market]


class PricePoint(BaseModel):
    month: Month
    price_kes_per_kg: float | None


class MarketPricesResponse(BaseModel):
    model_config = _example(
        {
            "market_id": 5671,
            "name": "Kibuye (Kisumu)",
            "unit": "KES/kg",
            "prices": [
                {"month": "2026-06", "price_kes_per_kg": 42.5},
                {"month": "2026-07", "price_kes_per_kg": None},
                {"month": "2026-08", "price_kes_per_kg": 45.2},
                {"month": "2026-09", "price_kes_per_kg": 48.9},
            ],
        }
    )

    market_id: int
    name: str
    unit: Literal["KES/kg"]
    prices: list[PricePoint]


class Alert(BaseModel):
    rank: Rank
    market_id: int
    market_name: str
    latitude: float
    longitude: float
    price_kes_per_kg: float
    score: Score
    source: Source


class NotScored(BaseModel):
    market_id: int
    market_name: str
    reason: Literal["no_price_3_months_ago", "no_price_history"]


class AlertsResponse(BaseModel):
    model_config = _example(
        {
            "month": "2026-09",
            "is_latest": True,
            "latest_data_month": "2026-09",
            "k": 4,
            "markets_reporting": 4,
            "alerts_shown": 3,
            "not_scored_count": 1,
            "model_version_id": MODEL_ID,
            "model": "xgboost",
            "is_stub": False,
            "replayed": True,
            "alerts": [
                {
                    "rank": 1,
                    **KIBUYE,
                    "latitude": -0.09,
                    "longitude": 34.77,
                    "price_kes_per_kg": 48.9,
                    "score": 0.71,
                    "source": "model",
                },
                {
                    "rank": 2,
                    **NAKURU,
                    "latitude": -0.3,
                    "longitude": 36.08,
                    "price_kes_per_kg": 41.3,
                    "score": 0.58,
                    "source": "model",
                },
                {
                    "rank": 3,
                    **KONGOWEA,
                    "latitude": -4.06,
                    "longitude": 39.66,
                    "price_kes_per_kg": 52.1,
                    "score": 0.18,
                    "source": "rule",
                },
            ],
            "not_scored": [{**NAIROBI, "reason": "no_price_3_months_ago"}],
        }
    )

    month: Month
    is_latest: bool
    latest_data_month: Month
    k: Annotated[int, Field(ge=0, le=5)]
    markets_reporting: Count
    alerts_shown: Count
    not_scored_count: Count
    model_version_id: str
    model: ModelKind
    is_stub: bool
    replayed: bool
    alerts: list[Alert]
    not_scored: list[NotScored]


class AccuracyCounts(BaseModel):
    alerts: Count
    spike: Count
    no_spike: Count
    pending: Count
    no_data: Count


class AccuracyRow(BaseModel):
    month: Month
    rank: Rank
    market_id: int
    market_name: str
    score: Score
    source: Source
    status: Literal["spike", "no_spike", "pending", "no_data"]
    resolved_at: datetime | None
    replayed: bool


def _accuracy_row(
    month: str, rank: int, market: dict[str, Any], score: float, status: str
) -> dict[str, Any]:
    """One example row."""
    return {
        "month": month,
        "rank": rank,
        **market,
        "score": score,
        "source": "model",
        "status": status,
        "resolved_at": None if status == "pending" else "2026-12-28T06:00:00Z",
        "replayed": True,
    }


class AccuracyResponse(BaseModel):
    model_config = _example(
        {
            "window": 12,
            "first_month": "2025-07",
            "last_matured_month": "2026-06",
            "latest_month": "2026-09",
            "counts": {"alerts": 6, "spike": 2, "no_spike": 2, "pending": 1, "no_data": 1},
            "rows": [
                _accuracy_row("2026-09", 1, KIBUYE, 0.71, "pending"),
                _accuracy_row("2026-06", 1, KONGOWEA, 0.66, "spike"),
                _accuracy_row("2026-06", 2, NAKURU, 0.52, "no_spike"),
                _accuracy_row("2026-03", 1, NAKURU, 0.61, "spike"),
                _accuracy_row("2026-03", 2, NAIROBI, 0.44, "no_data"),
                _accuracy_row("2025-11", 1, KIBUYE, 0.39, "no_spike"),
            ],
        }
    )

    window: Annotated[int, Field(ge=6, le=12)]
    first_month: Month | None
    last_matured_month: Month | None
    latest_month: Month | None
    counts: AccuracyCounts
    rows: list[AccuracyRow]


class MetricValue(BaseModel):
    window_label: str
    metric: str
    value: float | None


EXAMPLE_METRICS = [
    {"window_label": "matured_12m_to_2026-06", "metric": metric, "value": value}
    for metric, value in [
        ("precision_at_k", 0.3125),
        ("recall_at_k", 0.7143),
        ("pr_auc", 0.36),
        ("brier", 0.19),
        ("base_rate", 0.28),
        ("n_alerts", 48.0),
        ("n_positive", 21.0),
        ("n_months", 12.0),
        ("n_months_cap_binds", 3.0),
        ("lift_over_rule", 0.0417),
    ]
]


class EvaluationResponse(BaseModel):
    model_config = _example({"model_version_id": MODEL_ID, "results": EXAMPLE_METRICS})

    model_version_id: str
    results: list[MetricValue]


class DataHealthMonth(BaseModel):
    month: Month
    markets_reporting: Count
    k: Annotated[int, Field(ge=0, le=5)]
    fallback_count: Count
    fallback_rate: Annotated[float, Field(ge=0, le=1)]
    missing_lag_count: Count
    not_scored_count: Count


class DataHealthResponse(BaseModel):
    model_config = _example(
        {
            "months": [
                {
                    "month": "2026-08",
                    "markets_reporting": 5,
                    "k": 5,
                    "fallback_count": 1,
                    "fallback_rate": 0.2,
                    "missing_lag_count": 2,
                    "not_scored_count": 0,
                },
                {
                    "month": "2026-09",
                    "markets_reporting": 4,
                    "k": 4,
                    "fallback_count": 1,
                    "fallback_rate": 0.25,
                    "missing_lag_count": 2,
                    "not_scored_count": 1,
                },
            ]
        }
    )

    months: list[DataHealthMonth]


EXAMPLE_VERSION = {
    "model_version_id": MODEL_ID,
    "created_at": "2026-12-28T06:00:00Z",
    "model": "xgboost",
    "status": "active",
    "training_window": "2006-01..2024-12",
    "git_sha": "d25a014",
    "metrics": EXAMPLE_METRICS,
}


class ModelVersion(BaseModel):
    model_config = _example(EXAMPLE_VERSION)

    model_version_id: str
    created_at: datetime
    model: ModelKind
    status: Literal["candidate", "active", "retired"]
    training_window: str | None
    git_sha: str | None
    metrics: list[MetricValue]


class ModelVersionsResponse(BaseModel):
    model_config = _example(
        {
            "model_versions": [
                EXAMPLE_VERSION,
                {
                    "model_version_id": "rule-v1",
                    "created_at": "2026-12-27T06:00:00Z",
                    "model": "rule_3m",
                    "status": "retired",
                    "training_window": None,
                    "git_sha": None,
                    "metrics": [],
                },
            ]
        }
    )

    model_versions: list[ModelVersion]


RunStatus = Literal["running", "success", "waiting", "skipped", "failed"]


class PipelineRun(BaseModel):
    pipeline_run_id: int
    month: Month
    step: Literal["ingest", "outcomes", "score", "evaluate", "train"]
    trigger: Literal["manual", "scheduled", "backfill", "api"]
    status: RunStatus
    started_at: datetime
    finished_at: datetime | None
    error: str | None


class PipelineRunsResponse(BaseModel):
    model_config = _example(
        {
            "pipeline_runs": [
                {
                    "pipeline_run_id": 412,
                    "month": "2026-09",
                    "step": "train",
                    "trigger": "api",
                    "status": "running",
                    "started_at": "2026-12-28T06:05:00Z",
                    "finished_at": None,
                    "error": None,
                },
                {
                    "pipeline_run_id": 411,
                    "month": "2026-09",
                    "step": "score",
                    "trigger": "scheduled",
                    "status": "success",
                    "started_at": "2026-12-28T06:00:04Z",
                    "finished_at": "2026-12-28T06:00:06Z",
                    "error": None,
                },
            ]
        }
    )

    pipeline_runs: list[PipelineRun]


class RetrainRequest(BaseModel):
    month: Month | None = Field(default=None, description="Default: the newest data month")


class RetrainResponse(BaseModel):
    model_config = _example({"pipeline_run_id": 412, "month": "2026-09", "status": "running"})

    pipeline_run_id: int
    month: Month
    status: RunStatus
