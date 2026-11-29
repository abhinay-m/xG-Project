import pandas as pd
import pytest

from src.calibration import calibration_table, finishing_uncertainty


def shots_fixture() -> pd.DataFrame:
    return pd.DataFrame({
        "canonical_shot_id": ["a", "b", "c", "d"],
        "xg": [0.1, 0.1, 0.9, 0.9], "is_goal": [False, True, True, True],
        "season": ["2024/25"] * 4,
    })


def test_calibration_table_has_observed_and_expected_rates() -> None:
    result = calibration_table(shots_fixture(), bins=2)
    assert result.shots.sum() == 4
    assert result.expected_goals.sum() == pytest.approx(2.0)
    assert "calibration_gap" in result
    assert result.brier_score.notna().all()


def test_finishing_uncertainty_interval_contains_rate() -> None:
    result = finishing_uncertainty(shots_fixture())
    row = result.iloc[0]
    assert row.ci_low <= row.observed_conversion <= row.ci_high
