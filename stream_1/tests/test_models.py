"""Training, promotion, and importing offline work."""

import json
from pathlib import Path

import pandas as pd
import pytest

from stream_1.common.db import connect
from stream_1.pipeline.import_evaluation import ImportEvaluationError, import_evaluation
from stream_1.pipeline.import_model import ImportModelError, import_model
from stream_1.pipeline.promote import PromoteError, promote
from stream_1.pipeline.stored import read_prices
from stream_1.pipeline.train import train, training_rows
from stream_1.tests.pipeline_helpers import (
    add_prices,
    add_version,
    query,
    runs,
    snapshot,
    varied_prices,
)


def _statuses(url: str) -> dict[str, str]:
    return dict(query(url, "SELECT model_version_id, status FROM model_versions"))


def test_train_registers_a_candidate_once(pipeline_url: str, tmp_path: Path) -> None:
    add_prices(pipeline_url, varied_prices())
    version = train("2025-01", models_dir=tmp_path)
    assert version is not None and version.startswith("stub-2025-01-")
    assert _statuses(pipeline_url) == {"rule-v1": "active", version: "candidate"}
    row = query(
        pipeline_url,
        "SELECT model, training_window, git_sha, artifact_path, data_checksum"
        " FROM model_versions WHERE model_version_id = %s",
        version,
    )[0]
    path = tmp_path / f"{version}.json"
    assert row[:4] == ("stub", "2024-01..2024-10", "test", str(path))
    assert json.loads(path.read_text())["stub"] is True

    before = snapshot(pipeline_url)
    assert train("2025-01", models_dir=tmp_path) == version
    assert snapshot(pipeline_url) == before
    assert [run[3] for run in runs(pipeline_url)] == ["success", "skipped"]


def test_training_rows_end_three_months_earlier(pipeline_url: str) -> None:
    add_prices(pipeline_url, varied_prices())
    with connect(pipeline_url) as conn:
        rows = training_rows(conn, read_prices(conn, "2025-01"), "2025-01")
    assert rows["month"].max() == "2024-10"
    assert rows["label"].isin([0, 1]).all()


def test_train_skips_a_month_without_prices(pipeline_url: str, tmp_path: Path) -> None:
    add_prices(pipeline_url, varied_prices())
    assert train("2027-01", models_dir=tmp_path) is None
    assert _statuses(pipeline_url) == {"rule-v1": "active"}
    assert list(tmp_path.iterdir()) == []


def test_promote_and_roll_back(pipeline_url: str) -> None:
    for name in ("stub-a", "stub-b"):
        add_version(pipeline_url, name, "stub", "2024-01..2024-10")
    for version, others in [
        ("stub-a", {"rule-v1": "retired", "stub-b": "candidate"}),
        ("stub-b", {"rule-v1": "retired", "stub-a": "retired"}),
        ("stub-a", {"rule-v1": "retired", "stub-b": "retired"}),
        ("rule-v1", {"stub-a": "retired", "stub-b": "retired"}),
    ]:
        assert promote(version) is True
        assert _statuses(pipeline_url) == {version: "active", **others}
        assert promote(version) is False
        assert _statuses(pipeline_url) == {version: "active", **others}


def test_promote_unknown_version_changes_nothing(pipeline_url: str) -> None:
    with pytest.raises(PromoteError, match="unknown model version: nope"):
        promote("nope")
    assert _statuses(pipeline_url) == {"rule-v1": "active"}


def test_promote_prints_the_newest_metrics(
    pipeline_url: str, capsys: pytest.CaptureFixture[str]
) -> None:
    add_version(pipeline_url, "stub-a", "stub", "2024-01..2024-10")
    with connect(pipeline_url) as conn, conn.cursor() as cursor:
        cursor.executemany(
            "INSERT INTO evaluation_results VALUES ('rule-v1', %s, 'precision_at_k', %s)",
            [
                ("matured_12m_to_2025-01", 0.1),
                ("matured_12m_to_2025-02", 0.2),
                ("matured_12m_to_2025-02_rest", 0.3),
                ("matured_6m_to_2025-03", 0.4),
            ],
        )
    promote("stub-a")
    printed = capsys.readouterr().out
    assert "rule-v1: matured_12m_to_2025-02\n  precision_at_k: 0.2\n" in printed
    assert "stub-a: no matured_12m metrics yet" in printed


@pytest.fixture
def offline(tmp_path: Path) -> tuple[Path, Path, Path]:
    """An artifact, a parameters file, and an empty models folder."""
    artifact, params, models = tmp_path / "m.json", tmp_path / "p.json", tmp_path / "models"
    artifact.write_text('{"learner": {}, "version": [3, 0, 0]}')
    params.write_text('{"max_depth": 3}')
    models.mkdir()
    return artifact, params, models


def test_import_model(pipeline_url: str, offline: tuple[Path, Path, Path]) -> None:
    artifact, params, models = offline
    add_prices(pipeline_url, varied_prices())
    version = import_model(artifact, "2024-01..2024-10", params, models_dir=models)
    assert version.startswith("xgb-2025-01-")
    assert (models / f"{version}.json").read_bytes() == artifact.read_bytes()
    row = query(
        pipeline_url,
        "SELECT model, params_json, training_window, status FROM model_versions"
        " WHERE model_version_id = %s",
        version,
    )
    assert row == [("xgboost", {"max_depth": 3}, "2024-01..2024-10", "candidate")]

    before = snapshot(pipeline_url)
    assert import_model(artifact, "2024-01..2024-10", params, models_dir=models) == version
    assert snapshot(pipeline_url) == before
    artifact.write_text('{"learner": {"other": 1}}')
    with pytest.raises(ImportModelError, match="already exists with another artifact"):
        import_model(artifact, "2024-01..2024-10", params, models_dir=models)


@pytest.mark.parametrize(
    ("window", "content", "message"),
    [
        ("2024-10..2024-01", '{"learner": {}}', "not a window"),
        ("2024-10", '{"learner": {}}', "not a window"),
        ("2024-01..2024-10", '{"stub": true}', "not a native XGBoost JSON model"),
    ],
)
def test_import_model_refuses_bad_input(
    pipeline_url: str, offline: tuple[Path, Path, Path], window: str, content: str, message: str
) -> None:
    artifact, params, models = offline
    artifact.write_text(content)
    with pytest.raises(ImportModelError, match=message):
        import_model(artifact, window, params, models_dir=models)
    assert _statuses(pipeline_url) == {"rule-v1": "active"}


def _results_file(path: Path, *versions: str) -> Path:
    table = pd.DataFrame(
        {
            "model_version_id": list(versions),
            "window_label": "wf_2024-07_2024-12",
            "metric": "pr_auc",
            "value": [0.5, None][: len(versions)],
        }
    ).astype({"value": "float64"})
    table.to_parquet(path, index=False)
    return path


def test_import_evaluation(pipeline_url: str, tmp_path: Path) -> None:
    add_version(pipeline_url, "xgb-a", "xgboost", "2024-01..2024-10")
    path = _results_file(tmp_path / "e.parquet", "rule-v1", "xgboost")
    for _ in range(2):
        assert import_evaluation(path, "xgb-a") == 2
        assert snapshot(pipeline_url)["evaluation_results"] == [
            ("rule-v1", "wf_2024-07_2024-12", "pr_auc", 0.5),
            ("xgb-a", "wf_2024-07_2024-12", "pr_auc", None),
        ]


@pytest.mark.parametrize("xgb_version", [None, "nope", "rule-v1"])
def test_import_evaluation_loads_nothing_without_a_known_version(
    pipeline_url: str, tmp_path: Path, xgb_version: str | None
) -> None:
    path = _results_file(tmp_path / "e.parquet", "rule-v1", "xgboost")
    with pytest.raises(ImportEvaluationError):
        import_evaluation(path, xgb_version)
    assert snapshot(pipeline_url)["evaluation_results"] == []


def test_import_evaluation_refuses_a_bad_file(pipeline_url: str, tmp_path: Path) -> None:
    path = _results_file(tmp_path / "e.parquet", "rule-v1", "rule-v1")
    with pytest.raises(ImportEvaluationError, match="duplicate key"):
        import_evaluation(path, None)
    assert snapshot(pipeline_url)["evaluation_results"] == []
