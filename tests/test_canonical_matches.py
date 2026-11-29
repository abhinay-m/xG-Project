import pandas as pd
import pytest

from src.canonical_matches import CANONICAL_MATCH_COLUMNS, season_label, to_dim_match


def sample_matches() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "match_id": [123],
            "season": ["1718"],
            "date": ["2017-08-11"],
            "comp": ["eng"],
            "competition": ["Premier League"],
            "home_team_id": [32],
            "home_team": ["Man Utd"],
            "away_team_id": [10],
            "away_team": ["Other"],
            "home_score": [2],
            "away_score": [1],
            "home_score_90": [2],
            "away_score_90": [1],
            "home_ht_score": [1],
            "away_ht_score": [0],
            "venue": ["Old Trafford"],
            "home_manager": ["Manager A"],
            "away_manager": ["Manager B"],
            "extra_time": [False],
            "penalty_shootout": [False],
            "expanded_max_minute": [95],
            "n_events": [1400],
            "n_shots": [24],
            "n_own_goals_in_events": [0],
            "in_v1_scope": [True],
            "score_matches_events": [True],
            "xg_model": ["openplay_xg_v1"],
            "url": ["https://example.test/match/123"],
        }
    )


def test_season_label() -> None:
    assert season_label("1718") == "2017/18"
    assert season_label("2526") == "2025/26"


def test_dim_match_has_stable_canonical_identity() -> None:
    dim_match = to_dim_match(sample_matches())
    assert dim_match.columns.tolist() == list(CANONICAL_MATCH_COLUMNS)
    assert dim_match.loc[0, "canonical_match_id"] == "openplay:123"
    assert dim_match.loc[0, "season"] == "2017/18"
    assert dim_match.loc[0, "coverage_status"] == "complete_events"
    assert dim_match.loc[0, "score_validation_status"] == "validated"


def test_invalid_season_code_is_rejected() -> None:
    matches = sample_matches()
    matches.loc[0, "season"] = "invalid"
    with pytest.raises(ValueError, match="Invalid OpenPlay season code"):
        to_dim_match(matches)
