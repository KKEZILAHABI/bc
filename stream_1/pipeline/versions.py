"""Model versions: reading, naming and registering them."""

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import psycopg
from psycopg.types.json import Jsonb

RULE_VERSION = "rule-v1"
MODELS_DIR = Path("/models")


@dataclass(frozen=True)
class ActiveVersion:
    """The active row of model_versions."""

    model_version_id: str
    model: str
    training_window: str | None
    artifact_path: str | None

    @property
    def training_end(self) -> str:
        """The last training month."""
        if self.training_window is None:
            raise ValueError(f"{self.model_version_id} has no training window")
        return self.training_window.split("..")[1]


def read_active(conn: psycopg.Connection) -> ActiveVersion:
    """The active version. There must be one."""
    row = conn.execute(
        "SELECT model_version_id, model, training_window, artifact_path"
        " FROM model_versions WHERE status = 'active'"
    ).fetchone()
    if row is None:
        raise RuntimeError("no model version is active")
    return ActiveVersion(*row)


def version_exists(conn: psycopg.Connection, model_version_id: str) -> bool:
    """True if the version is registered, whatever its status."""
    row = conn.execute(
        "SELECT 1 FROM model_versions WHERE model_version_id = %s", (model_version_id,)
    )
    return row.fetchone() is not None


def make_version_id(prefix: str, month: str, data_checksum: str, git_sha: str) -> str:
    """The same data and code always give the same ID (contract 3)."""
    digest = hashlib.sha256(f"{data_checksum}:{git_sha}".encode()).hexdigest()
    return f"{prefix}-{month}-{digest[:8]}"


def register_candidate(
    conn: psycopg.Connection,
    model_version_id: str,
    *,
    model: str,
    params: dict[str, Any],
    training_window: str,
    data_checksum: str,
    git_sha: str,
    artifact_path: Path,
) -> None:
    """Add a version as a candidate. Only promote changes that."""
    conn.execute(
        "INSERT INTO model_versions (model_version_id, model, params_json, training_window,"
        " data_checksum, git_sha, artifact_path, status)"
        " VALUES (%s, %s, %s, %s, %s, %s, %s, 'candidate')",
        (
            model_version_id,
            model,
            Jsonb(params),
            training_window,
            data_checksum,
            git_sha,
            str(artifact_path),
        ),
    )
