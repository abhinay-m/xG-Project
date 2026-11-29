import pandas as pd

from src.context_analysis import manager_performance, premier_league_team_benchmark


def test_manager_performance_aggregates_match_derived_context() -> None:
    shots = pd.DataFrame({
        "season": ["2024/25", "2024/25"], "manager": ["Manager A"] * 2,
        "canonical_shot_id": ["a", "b"], "canonical_match_id": ["m1", "m2"],
        "xg": [0.2, 0.3], "is_goal": [True, False],
    })
    result = manager_performance(shots)
    assert result.loc[0, "matches"] == 2
    assert result.loc[0, "goals_minus_xg"] == 0.5


def test_team_benchmark_marks_united_and_ranks_xg() -> None:
    shots = pd.DataFrame({
        "comp": ["eng", "eng", "eng"], "season": ["2425"] * 3,
        "match_id": [1, 1, 1], "team_id": [32, 32, 10], "team": ["Man Utd", "Man Utd", "Other"],
        "xg": [0.2, 0.3, 0.1], "is_goal": [True, False, False],
    })
    matches = pd.DataFrame({
        "comp": ["eng"], "season": ["2425"], "match_id": [1],
        "home_team_id": [32], "away_team_id": [10],
    })
    result = premier_league_team_benchmark(shots, matches)
    united = result[result.team_id.eq(32)].iloc[0]
    assert bool(united.is_manchester_united)
    assert united.xg_per_match == 0.5
