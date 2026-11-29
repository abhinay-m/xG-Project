import pandas as pd
import pytest

from src.team_scope import filter_team_matches, resolve_team_id, summarize_team_matches


def sample_matches() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "match_id": [1, 2, 3],
            "season": ["2425", "2425", "2526"],
            "date": ["2025-01-01", "2025-01-02", "2025-08-01"],
            "home_team_id": [32, 10, 32],
            "home_team": ["Man Utd", "Other", "Man Utd"],
            "away_team_id": [10, 32, 20],
            "away_team": ["Other", "Man Utd", "Other"],
            "n_events": [100, 0, 120],
            "n_shots": [20, 18, 22],
            "in_v1_scope": [True, True, True],
        }
    )


def test_resolve_team_id() -> None:
    teams = pd.DataFrame({"team_id": [32], "team": ["Man Utd"]})
    assert resolve_team_id(teams) == 32


def test_filter_team_matches_includes_home_and_away() -> None:
    scoped = filter_team_matches(sample_matches())
    assert scoped["match_id"].tolist() == [1, 2, 3]


def test_summary_exposes_missing_events() -> None:
    summary = summarize_team_matches(sample_matches())
    assert summary.loc[summary["season"].eq("2425"), "matches"].item() == 2
    assert summary.loc[summary["season"].eq("2425"), "missing_event_matches"].item() == 1


def test_duplicate_team_name_is_rejected() -> None:
    teams = pd.DataFrame({"team_id": [32, 33], "team": ["Man Utd", "Man Utd"]})
    with pytest.raises(ValueError, match="Expected one team row"):
        resolve_team_id(teams)
