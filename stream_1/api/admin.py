"""The admin actions of contract 5: the key check, retrain and promote."""

import logging
import secrets
from typing import Annotated

import psycopg
from fastapi import Security
from fastapi.security import APIKeyHeader

from stream_1.api import queries
from stream_1.api.errors import ApiError
from stream_1.api.models import ModelVersion
from stream_1.common.db import connect
from stream_1.common.settings import get_settings
from stream_1.pipeline.promote import promote
from stream_1.pipeline.runs import Run, insert_run
from stream_1.pipeline.train import train

log = logging.getLogger(__name__)

# Any fixed number works, as long as it differs from those of the migration runner and run.py
RETRAIN_LOCK_ID = 3407003
# A training run that started longer ago than this is taken as stuck (contract 5)
STUCK_AFTER_MINUTES = 30

# Declared as a security scheme, so the spec marks the header as needed for admin calls.
# auto_error is off because the contract's own codes are used instead.
admin_key = APIKeyHeader(
    name="X-Admin-Key", auto_error=False, description="Compared with ADMIN_API_KEY"
)


def require_admin_key(given: Annotated[str | None, Security(admin_key)]) -> None:
    """Let a request pass only with the right key. The key must never be logged."""
    expected = get_settings().admin_api_key.get_secret_value()
    if not expected:
        raise ApiError("admin_disabled")
    # Bytes, because compare_digest refuses non-ASCII text; Starlette decodes headers as latin-1
    if given is None or not secrets.compare_digest(
        given.encode("latin-1"), expected.encode("utf-8")
    ):
        raise ApiError("unauthorized")


def start_retrain(month: str | None) -> tuple[Run, str]:
    """Log a training run as running, by default for the newest data month.

    The lock makes the check and the insert one step, so two calls cannot both start.
    """
    with connect() as conn:
        conn.execute("SELECT pg_advisory_xact_lock(%s)", (RETRAIN_LOCK_ID,))
        busy = conn.execute(
            "SELECT 1 FROM pipeline_runs WHERE step = 'train' AND status = 'running'"
            " AND started_at > now() - make_interval(mins => %s) LIMIT 1",
            (STUCK_AFTER_MINUTES,),
        ).fetchone()
        if busy is not None:
            raise ApiError("train_in_progress")
        month = month or queries.latest_data_month(conn)
        if month is None:
            raise ApiError("invalid_request", "No prices are stored, so there is no default month")
        return insert_run(conn, month, "train", "api"), month


def finish_retrain(run: Run, month: str) -> None:
    """Train in the background. train finishes the row of the run, also when it fails."""
    try:
        train(month, trigger="api", run=run)
    except Exception:
        # The response is already sent, so the log and the row are the only places to report it
        log.exception("Retrain for %s failed (pipeline run %s)", month, run.pipeline_run_id)


def promote_version(conn: psycopg.Connection, model_version_id: str) -> ModelVersion:
    """Make a version active, and return it as it is afterwards."""
    queries.check_version(conn, model_version_id)
    if not promote(model_version_id):
        raise ApiError("already_active")
    versions = {version.model_version_id: version for version in queries.read_model_versions(conn)}
    return versions[model_version_id]
