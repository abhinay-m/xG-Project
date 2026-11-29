import pandas as pd

from src.score_state import reconstruct_score_state, validate_final_scores


def test_score_state_excludes_current_goal_and_handles_own_goal() -> None:
    dim_match = pd.DataFrame({
        "source_match_id": [1], "home_team_id": [32], "away_team_id": [10],
    })
    events = pd.DataFrame({
        "match_id": [1, 1, 1], "event_id": [10, 20, 30], "event_id_sub": [0, 0, 0],
        "expanded_minute": [5, 12, 20], "minute": [5, 12, 20], "second": [0, 0, 0],
        "period": ["FirstHalf"] * 3, "team_id": [32, 10, 10],
        "type": ["Goal", "Goal", "SavedShot"], "is_goal": [True, True, False],
        "q_GoalDisallowed": [False, False, False], "q_OwnGoal": [False, True, False],
    })
    shots = pd.DataFrame({
        "source_match_id": [1, 1, 1], "source_event_id": [10, 20, 30],
        "source_event_sub_id": [0, 0, 0], "team_id": [32, 10, 10],
        "home_away": ["home", "away", "away"], "opponent_id": [10, 32, 32],
    })
    result = reconstruct_score_state(events, shots, dim_match)
    assert result[["team_score_before", "opponent_score_before", "game_state"]].values.tolist() == [
        [0, 0, "drawing"], [0, 1, "trailing"], [0, 2, "trailing"],
    ]


def test_final_score_validation_counts_own_goal_for_opponent() -> None:
    dim_match = pd.DataFrame({
        "source_match_id": [1], "home_team_id": [32], "away_team_id": [10],
        "home_score": [2], "away_score": [0],
    })
    events = pd.DataFrame({
        "match_id": [1, 1], "event_id": [10, 20], "event_id_sub": [0, 0],
        "expanded_minute": [5, 12], "minute": [5, 12], "second": [0, 0],
        "period": ["FirstHalf"] * 2, "team_id": [32, 10],
        "type": ["Goal", "Goal"], "is_goal": [True, True],
        "q_GoalDisallowed": [False, False], "q_OwnGoal": [False, True],
    })
    report = validate_final_scores(events, dim_match)
    assert bool(report.loc[0, "score_matches_events"])
