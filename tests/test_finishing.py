import pandas as pd
import pytest

from src.finishing import aggregate_finishing, write_finishing_table


def shot_fixture() -> pd.DataFrame:
    return pd.DataFrame({
        "canonical_shot_id": ["a", "b", "c"],
        "season": ["2024/25", "2024/25", "2025/26"],
        "xg": [0.2, 0.3, 0.0],
        "is_goal": [True, False, False],
    })


def test_aggregate_finishing_calculates_residuals_and_rates() -> None:
    result = aggregate_finishing(shot_fixture())
    row = result[result.season.eq("2024/25")].iloc[0]
    assert row.shots == 2
    assert row.goals == 1
    assert row.xg == pytest.approx(0.5)
    assert row.goals_minus_xg == pytest.approx(0.5)
    assert row.observed_conversion == pytest.approx(0.5)
    assert row.expected_conversion == pytest.approx(0.25)
    assert row.finishing_ratio == pytest.approx(2.0)


def test_aggregate_finishing_rejects_duplicate_shot_ids() -> None:
    shots = pd.concat([shot_fixture(), shot_fixture().iloc[[0]]], ignore_index=True)
    with pytest.raises(ValueError, match="unique"):
        aggregate_finishing(shots)


def test_write_finishing_table_round_trips(tmp_path) -> None:
    table = aggregate_finishing(shot_fixture())
    output = write_finishing_table(table, tmp_path / "finishing.parquet")
    assert len(pd.read_parquet(output)) == 2
