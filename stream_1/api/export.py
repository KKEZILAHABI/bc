"""Write contracts/openapi.json from the app."""

import json
import logging
from pathlib import Path

from stream_1.api.main import app

OPENAPI_FILE = Path(__file__).resolve().parents[2] / "contracts" / "openapi.json"

log = logging.getLogger(__name__)


def openapi_text() -> str:
    """Return the spec as text, with sorted keys and an indent of 2."""
    return json.dumps(app.openapi(), indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def export_openapi() -> None:
    """Replace contracts/openapi.json with a fresh export."""
    OPENAPI_FILE.write_text(openapi_text(), encoding="utf-8")
    log.info("Wrote %s", OPENAPI_FILE)
