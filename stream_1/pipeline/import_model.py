"""The import-model command: register a model that was trained offline."""

import json
import shutil
from pathlib import Path
from typing import Any

from stream_1.common.db import connect
from stream_1.common.months import parse_month, shift_month
from stream_1.common.settings import get_settings
from stream_1.pipeline import versions
from stream_1.pipeline.outcomes import LABEL_MONTHS
from stream_1.pipeline.stored import prices_checksum, read_prices


class ImportModelError(RuntimeError):
    """The model cannot be imported."""


def import_model(
    path: Path,
    training_window: str,
    params_path: Path,
    *,
    url: str | None = None,
    models_dir: Path | None = None,
) -> str:
    """Copy the artifact to the volume and register a candidate. Returns the version ID."""
    training_end = _check_window(training_window)
    if "learner" not in _read_object(path):
        raise ImportModelError(f"{path} is not a native XGBoost JSON model")
    params = _read_object(params_path)
    month = shift_month(training_end, LABEL_MONTHS)
    git_sha = get_settings().git_sha
    with connect(url) as conn:
        checksum = prices_checksum(read_prices(conn, month))
        version_id = versions.make_version_id("xgb", month, checksum, git_sha)
        target = (models_dir or versions.MODELS_DIR) / f"{version_id}.json"
        if versions.version_exists(conn, version_id):
            if not target.is_file() or target.read_bytes() != path.read_bytes():
                raise ImportModelError(f"{version_id} already exists with another artifact")
            print(f"import-model: {version_id} already exists, nothing changed")
            return version_id
        shutil.copyfile(path, target)
        versions.register_candidate(
            conn,
            version_id,
            model="xgboost",
            params=params,
            training_window=training_window,
            data_checksum=checksum,
            git_sha=git_sha,
            artifact_path=target,
        )
    print(f"import-model: candidate {version_id}, window {training_window}")
    return version_id


def _check_window(training_window: str) -> str:
    """Return the last month of a YYYY-MM..YYYY-MM window."""
    first, separator, last = training_window.partition("..")
    if not separator or parse_month(first) > parse_month(last):
        raise ImportModelError(f"not a window YYYY-MM..YYYY-MM: {training_window!r}")
    return last


def _read_object(path: Path) -> dict[str, Any]:
    content = json.loads(path.read_text())
    if not isinstance(content, dict):
        raise ImportModelError(f"{path} does not hold a JSON object")
    return content
