import pandas as pd
import pytest

from src.game_state_analysis import aggregate_game_state, state_exposure


def test_state_exposure_and_per90_rates() -> None:
    dim_match = pd.DataFrame({
        "source_match_id": [1], "season": ["2024/25"], "home_team_id": [32], "away_team_id": [10], "match_duration_minutes": [90],
    })
    events = pd.DataFrame({
        "match_id": [1], "event_id": [10], "event_id_sub": [0], "expanded_minute": [30], "second": [0],
        "team_id": [32], "type": ["Goal"], "is_goal": [True], "q_GoalDisallowed": [False], "q_OwnGoal": [False],
    })
    exposure = state_exposure(events, dim_match, 32)
    assert exposure.set_index("game_state").loc["drawing", "exposure_seconds"] == 1800
    assert exposure.set_index("game_state").loc["leading", "exposure_seconds"] == 3600

    shots = pd.DataFrame({
        "source_match_id": [1, 1], "season": ["2024/25", "2024/25"], "game_state": ["drawing", "leading"],
        "canonical_shot_id": ["a", "b"], "xg": [0.2, 0.3], "is_goal": [False, True],
    })
    result = aggregate_game_state(shots, exposure)
    leading = result[result.game_state.eq("leading")].iloc[0]
    assert leading.goals_per_90 == pytest.approx(1.5)
    assert leading.xg_per_90 == pytest.approx(0.45)
