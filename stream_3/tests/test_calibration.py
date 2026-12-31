import numpy as np
import pytest

from stream_3 import calibration


def test_no_calibration_is_built() -> None:
    assert calibration.CALIBRATION_IMPLEMENTED is False


def test_bins_cover_every_row_in_score_order() -> None:
    rng = np.random.default_rng(0)
    p = rng.random(53)
    y = (rng.random(53) < p).astype(float)
    table = calibration.reliability_table(y, p, n_bins=5)
    assert table["n"].sum() == 53 and len(table) == 5
    assert table["n_positives"].sum() == int(y.sum())
    assert table["mean_score"].is_monotonic_increasing


def test_perfect_and_overconfident_cases() -> None:
    perfect = calibration.calibration_summary([0, 0, 1, 1], [0.0, 0.0, 1.0, 1.0], n_bins=2)
    assert perfect["ece"] == 0 and perfect["brier"] == 0 and perfect["bias"] == 0
    over = calibration.calibration_summary([0, 0, 0, 1], [0.9, 0.9, 0.9, 0.9], n_bins=2)
    assert over["bias"] > 0.5 and over["ece"] > 0.5


def test_tiny_and_constant_inputs_do_not_crash() -> None:
    assert calibration.reliability_table([0, 1, 0, 1], [0.5] * 4, n_bins=3)["n"].sum() == 4
    assert len(calibration.reliability_table([1], [0.3], n_bins=5)) == 1


@pytest.mark.parametrize(("y", "p"), [([], []), ([0, 1], [0.1]), ([0, float("nan")], [0.1, 0.2])])
def test_bad_input_is_refused(y: list, p: list) -> None:
    with pytest.raises(ValueError, match="y_true and p"):
        calibration.reliability_table(y, p, 2)
