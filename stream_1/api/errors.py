"""The contract's error shape, its codes, and the handlers that produce it."""

import logging
from collections.abc import Awaitable, Callable
from typing import Any

import psycopg
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from starlette.exceptions import HTTPException

from stream_1.api.models import ErrorResponse

log = logging.getLogger(__name__)

# Code -> HTTP status and default message (contract 5)
ERRORS: dict[str, tuple[int, str]] = {
    "unauthorized": (401, "The X-Admin-Key header is missing or wrong"),
    "market_not_found": (404, "No market has this market_id"),
    "month_not_scored": (404, "This month has no predictions"),
    "model_version_not_found": (404, "No model version has this model_version_id"),
    "not_found": (404, "This URL does not exist"),
    "method_not_allowed": (405, "This URL does not accept this HTTP method"),
    "already_active": (409, "This model version is already active"),
    "train_in_progress": (409, "A training run is already in progress"),
    "invalid_request": (422, "The request is not valid"),
    "internal_error": (500, "An unexpected error occurred"),
    "database_unavailable": (503, "The database is not available"),
    "admin_disabled": (503, "Admin calls are disabled: ADMIN_API_KEY is empty"),
    "not_implemented": (503, "This endpoint is not implemented yet"),
}


class ApiError(Exception):
    """An error with a contract code. Raise it in a route to return that error."""

    def __init__(self, code: str, message: str | None = None) -> None:
        self.code = code
        self.status, default = ERRORS[code]
        self.message = message or default
        super().__init__(f"{code}: {self.message}")


def _body(code: str, message: str) -> dict[str, Any]:
    return {"error": {"code": code, "message": message}}


def _response(error: ApiError, headers: Any = None) -> JSONResponse:
    return JSONResponse(_body(error.code, error.message), error.status, headers=headers)


def error_responses(*codes: str) -> dict[int | str, dict[str, Any]]:
    """Declare error codes on a route, with one named example per code."""
    declared: dict[int | str, dict[str, Any]] = {}
    for code in codes:
        status, message = ERRORS[code]
        entry = declared.setdefault(
            status,
            {"model": ErrorResponse, "content": {"application/json": {"examples": {}}}},
        )
        entry["content"]["application/json"]["examples"][code] = {"value": _body(code, message)}
    for entry in declared.values():
        entry["description"] = ", ".join(entry["content"]["application/json"]["examples"])
    return declared


def _validation_message(exc: RequestValidationError) -> str:
    """Name each bad field and what is wrong with it."""
    return "; ".join(
        f"{'.'.join(str(part) for part in error['loc'])}: {error['msg']}" for error in exc.errors()
    )


async def _on_api_error(_: Request, exc: ApiError) -> Response:
    return _response(exc)


async def _on_validation_error(_: Request, exc: RequestValidationError) -> Response:
    return _response(ApiError("invalid_request", _validation_message(exc)))


async def _on_database_error(_: Request, exc: psycopg.OperationalError) -> Response:
    log.error("Database unavailable", exc_info=exc)
    return _response(ApiError("database_unavailable"))


async def _on_http_error(_: Request, exc: HTTPException) -> Response:
    """Convert the errors that the framework itself raises."""
    codes = {404: "not_found", 405: "method_not_allowed", 400: "invalid_request"}
    if exc.status_code not in codes:
        raise exc  # reaches catch_unknown_errors
    return _response(ApiError(codes[exc.status_code]), headers=exc.headers)


async def catch_unknown_errors(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Log any other error and return internal_error, without its details.

    A middleware and not an exception handler, because FastAPI runs the handler for
    Exception outside the CORS middleware, and a browser could then not read the error.
    """
    try:
        return await call_next(request)
    except Exception:
        log.exception("Unexpected error in %s %s", request.method, request.url.path)
        return _response(ApiError("internal_error"))


def register_error_handlers(app: FastAPI) -> None:
    """Give every error the contract's shape. Call it before adding the CORS middleware."""
    app.add_exception_handler(ApiError, _on_api_error)
    app.add_exception_handler(RequestValidationError, _on_validation_error)
    app.add_exception_handler(psycopg.OperationalError, _on_database_error)
    app.add_exception_handler(HTTPException, _on_http_error)
    app.middleware("http")(catch_unknown_errors)
