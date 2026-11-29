import pandas as pd
import pytest

from src.player_analysis import player_chance_creation, player_shooting


def shots_fixture() -> pd.DataFrame:
    return pd.DataFrame({
        "player_id": [1, 1, 2], "player": ["A", "A", "B"], "season": ["2024/25"] * 3,
        "canonical_shot_id": ["a", "b", "c"], "xg": [0.2, 0.4, 0.1],
        "is_goal": [True, False, False], "assisting_player_id": [9, 9, None],
        "assisting_player": ["Creator", "Creator", None],
    })


def test_player_shooting_and_chance_creation() -> None:
    shooting = player_shooting(shots_fixture())
    row = shooting[shooting.player.eq("A")].iloc[0]
    assert row.shots == 2
    assert row.goals == 1
    assert row.goals_minus_xg == pytest.approx(0.4)
    creation = player_chance_creation(shots_fixture())
    assert creation.loc[0, "assisted_shots"] == 2
    assert creation.loc[0, "xg_created"] == pytest.approx(0.6)
