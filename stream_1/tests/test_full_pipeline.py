"""The whole pipeline on the pinned data with the stubs."""

from pathlib import Path

import pytest

from stream_1.common.months import shift_month
from stream_1.pipeline import versions
from stream_1.pipeline.__main__ import main
from stream_1.tests.pipeline_helpers import query, runs, snapshot


def test_bootstrap_train_promote_backfill(
    pipeline_url: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    url = pipeline_url
    monkeypatch.setattr(versions, "MODELS_DIR", tmp_path)
    main(["bootstrap"])
    # 2021-01 to 2026-09 is 69 months; 2023-11 has no price
    assert len(runs(url)) == 1 + 68 * 3
    assert {trigger for _, _, trigger, _ in runs(url)} == {"backfill"}

    main(["train", "--month", "2025-03"])
    ((version, window),) = query(
        url, "SELECT model_version_id, training_window FROM model_versions WHERE model = 'stub'"
    )
    assert window == "2006-01..2024-12"
    main(["promote", "--model-version-id", version])
    main(["backfill", "--from", "2025-03", "--to", "2026-09"])
    assert "failed" not in {status for *_, status in runs(url)}

    sets: dict[str, set[str]] = {}
    for month, name in query(
        url,
        "SELECT month, model_version_id FROM predictions"
        " UNION SELECT month, model_version_id FROM unscored_markets",
    ):
        sets.setdefault(month, set()).add(name)
    replayed = [shift_month("2025-03", i) for i in range(19)]
    assert {m for m, names in sets.items() if names == {"rule-v1", version}} == set(replayed)
    assert {m for m, names in sets.items() if names == {"rule-v1"}} == {
        month for month in sets if month < "2025-03"
    }
    assert min(sets) == "2021-01" and len(sets) == 68

    # Ranks are 1, 2, 3 ... in every set
    gaps = query(
        url,
        "SELECT model_version_id, month FROM predictions GROUP BY 1, 2"
        " HAVING min(rank) <> 1 OR max(rank) <> count(*)",
    )
    assert gaps == []

    # Each reporting market is in exactly one of the two tables, for each set
    for month, names in sets.items():
        reporting = query(
            url, "SELECT market_id FROM prices_monthly WHERE month = %s ORDER BY 1", month
        )
        for name in names:
            stored = query(
                url,
                "SELECT market_id FROM predictions WHERE month = %s AND model_version_id = %s"
                " UNION ALL SELECT market_id FROM unscored_markets"
                " WHERE month = %s AND model_version_id = %s ORDER BY 1",
                month, name, month, name,
            )  # fmt: skip
            assert stored == reporting, (month, name)

    labels = query(
        url,
        "SELECT model_version_id, max(right(window_label, 7)) FROM evaluation_results"
        " WHERE window_label ~ '^matured_[0-9]+m_to_[0-9-]{7}$' GROUP BY 1 ORDER BY 1",
    )
    assert labels == [("rule-v1", "2026-06"), (version, "2026-06")]
    assert query(url, "SELECT max(month) FROM outcomes") == [("2026-06",)]

    # Months count if a set exists: 2023-11 has no price, 2024-02 has only unscored markets
    months = "SELECT value FROM evaluation_results WHERE model_version_id = 'rule-v1'"
    months += " AND metric = 'n_months' AND window_label = 'matured_12m_to_2024-06'"
    assert query(url, months) == [(11,)]

    before = snapshot(url)
    main(["backfill", "--from", "2026-06", "--to", "2026-09"])
    main(["train", "--month", "2025-03"])
    main(["bootstrap"])
    assert snapshot(url) == before
