"""Minimal API: only the health endpoint for now."""

from fastapi import FastAPI

app = FastAPI(title="Maize price spike early warning")


@app.get("/api/v1/health")
def health() -> dict[str, str]:
    """Report that the API is up."""
    return {"status": "ok"}
