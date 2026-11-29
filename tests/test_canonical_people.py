import pandas as pd
import pytest

from src.canonical_people import to_dim_manager, to_dim_player


def test_player_dimension() -> None:
    players = pd.DataFrame(
        {
            "player_id": [32],
            "player": ["Example Player"],
            "main_position": ["ST"],
            "first_match": ["2020-01-01"],
            "last_match": ["2025-01-01"],
            "n_appearances": [10],
            "n_starts": [8],
            "minutes": [700],
            "last_team": ["Man Utd"],
            "teams": ["Man Utd"],
        }
    )
    result = to_dim_player(players)
    assert result.loc[0, "source_name"] == "openplay"
    assert result.loc[0, "preferred_position"] == "ST"


def test_manager_dimension_is_match_derived() -> None:
    matches = pd.DataFrame(
        {
            "date": ["2020-01-01", "2020-02-01", "2021-01-01"],
            "home_manager": ["Manager A", "Manager A", "Manager B"],
            "away_manager": ["Manager B", "Manager C", "Manager A"],
        }
    )
    result = to_dim_manager(matches)
    manager_a = result[result["manager"].eq("Manager A")].iloc[0]
    assert manager_a["matches_managed"] == 3
    assert manager_a["status"] == "unclassified"
    assert manager_a["appointment_date"] is pd.NaT


def test_duplicate_player_ids_are_rejected() -> None:
    players = pd.DataFrame(
        {
            "player_id": [32, 32],
            "player": ["A", "B"],
            "main_position": ["ST", "GK"],
            "first_match": ["2020-01-01", "2020-01-01"],
            "last_match": ["2025-01-01", "2025-01-01"],
        }
    )
    with pytest.raises(ValueError, match="Player IDs must be unique"):
        to_dim_player(players)
