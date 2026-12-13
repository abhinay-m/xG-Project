import pandas as pd

from src.canonical_matches import to_dim_match
from src.canonical_people import to_dim_player
from src.canonical_shots import to_fact_shots
from src.canonical_shots import write_fact_shots
from src.tests_fixture import shot_fixture


def match_fixture() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "match_id": [123], "season": ["2425"], "date": ["2025-01-01"],
            "comp": ["eng"], "competition": ["Premier League"],
            "home_team_id": [32], "home_team": ["Man Utd"],
            "away_team_id": [10], "away_team": ["Other"],
            "home_score": [2], "away_score": [1], "home_score_90": [2],
            "away_score_90": [1], "home_ht_score": [1], "away_ht_score": [0],
            "venue": ["Old Trafford"], "home_manager": ["Manager A"],
            "away_manager": ["Manager B"], "extra_time": [False],
            "penalty_shootout": [False], "expanded_max_minute": [95],
            "n_events": [100], "n_shots": [1], "n_own_goals_in_events": [0],
            "in_v1_scope": [True], "score_matches_events": [True],
            "xg_model": ["openplay_xg_v1"], "url": ["https://example.test/123"],
        }
    )


def test_fact_shots_enriches_match_context() -> None:
    fact = to_fact_shots(shot_fixture(), to_dim_match(match_fixture()))
    assert fact.loc[0, "canonical_shot_id"] == "openplay:123:2:0"
    assert fact.loc[0, "season"] == "2024/25"
    assert fact.loc[0, "opponent"] == "Other"
    assert fact.loc[0, "home_away"] == "home"
    assert fact.loc[0, "manager"] == "Manager A"
    assert fact.loc[0, "elapsed_seconds"] == 467
    assert fact.loc[0, "source_url"] == "https://example.test/123"


def test_fact_shots_writes_parquet(tmp_path) -> None:
    fact = to_fact_shots(shot_fixture(), to_dim_match(match_fixture()))
    output = write_fact_shots(fact, tmp_path / "fact_shots.parquet")
    restored = pd.read_parquet(output)
    assert len(restored) == 1
    assert restored.loc[0, "canonical_shot_id"] == "openplay:123:2:0"


def test_fact_shots_can_attach_provider_player_position() -> None:
    players = to_dim_player(
        pd.DataFrame(
            {
                "player_id": [11], "player": ["Example"], "main_position": ["FW"],
                "first_match": ["2024-01-01"], "last_match": ["2025-01-01"],
            }
        )
    )
    fact = to_fact_shots(shot_fixture(), to_dim_match(match_fixture()), players)
    assert fact.loc[0, "preferred_position"] == "FW"
