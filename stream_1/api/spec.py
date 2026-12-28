"""Adds the examples to the generated OpenAPI spec."""

from typing import Any

from fastapi import FastAPI

from stream_1.api import models


def _add_examples(spec: dict[str, Any]) -> None:
    """Put each model's example on its schema and on every success response that uses it."""
    schemas = spec["components"]["schemas"]
    for operations in spec["paths"].values():
        for operation in operations.values():
            for status, response in operation["responses"].items():
                if not status.startswith("2"):
                    continue
                content = response["content"]["application/json"]
                name = content["schema"]["$ref"].rsplit("/", 1)[-1]
                example = models.example_of(getattr(models, name))
                content["example"] = example
                schemas[name]["examples"] = [example]


def install_spec(app: FastAPI) -> None:
    """Add the examples after FastAPI has built the spec.

    FastAPI drops every null while building it, but contract 5 wants explicit nulls.
    """
    build = app.openapi

    def openapi() -> dict[str, Any]:
        if app.openapi_schema is None:
            _add_examples(build())
        return app.openapi_schema

    app.openapi = openapi
