"""The FastAPI app."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from stream_1.api.errors import register_error_handlers
from stream_1.api.routes import router
from stream_1.api.spec import install_spec
from stream_1.common.settings import get_settings


def create_app(cors_origins: str) -> FastAPI:
    """Build the app. cors_origins is a comma-separated list."""
    app = FastAPI(title="Maize price spike early warning", version="1.0")
    app.include_router(router)
    install_spec(app)
    register_error_handlers(app)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[origin.strip() for origin in cors_origins.split(",") if origin.strip()],
        allow_methods=["GET", "POST"],
        allow_headers=["X-Admin-Key"],
    )
    return app


app = create_app(get_settings().cors_origins)
