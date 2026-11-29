import pandas as pd

from src.presentation import calibration_curve, finishing_trend, game_state_rates, shot_map


def test_presentation_builders_return_figures() -> None:
    finishing = pd.DataFrame({"season": ["2024/25"], "xg": [1.0], "goals": [2]})
    state = pd.DataFrame({"game_state": ["drawing"], "shots_per_90": [8], "xg_per_90": [1], "goals_per_90": [1]})
    shots = pd.DataFrame({"x_coordinate": [90], "y_coordinate": [50], "xg": [0.2], "is_goal": [False], "player": ["Player"]})
    calibration = pd.DataFrame({"expected_rate": [0.1], "observed_rate": [0.12]})
    assert len(finishing_trend(finishing).data) == 2
    assert len(game_state_rates(state).data) == 3
    assert len(shot_map(shots).data) == 1
    assert len(calibration_curve(calibration).data) == 2
