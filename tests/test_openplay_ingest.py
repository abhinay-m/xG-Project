import pandas as pd
import pytest

from src.openplay_ingest import to_canonical_shots, validate_shot_schema


def sample_shots() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "comp": ["eng"],
            "season": ["2425"],
            "match_id": [1],
            "event_id": [2],
            "event_id_sub": [0],
            "period": ["FirstHalf"],
            "minute": [7],
            "second": [47],
            "team_id": [10],
            "team": ["Manchester United"],
            "player_id": [11],
            "player": ["Example Player"],
            "result": ["MissedShots"],
            "is_goal": [False],
            "is_own_goal": [False],
            "is_blocked": [False],
            "is_penalty": [False],
            "is_shootout": [False],
            "is_disallowed": [False],
            "x": [86.7],
            "y": [27.8],
            "distance_m": [20.5],
            "visible_angle": [0.24],
            "xg": [0.05],
            "xg_model": ["openplay_xg_v1"],
        }
    )


def test_valid_shot_schema_maps_to_canonical_fields() -> None:
    canonical = to_canonical_shots(sample_shots())
    assert canonical.loc[0, "source_name"] == "openplay"
    assert canonical.loc[0, "x_coordinate"] == 86.7
    assert canonical.loc[0, "source_model"] == "openplay_xg_v1"


def test_missing_provider_field_is_rejected() -> None:
    shots = sample_shots().drop(columns="xg")
    with pytest.raises(ValueError, match="missing columns"):
        validate_shot_schema(shots)


def test_invalid_coordinates_are_rejected() -> None:
    shots = sample_shots()
    shots.loc[0, "x"] = 101
    with pytest.raises(ValueError, match="x coordinates"):
        validate_shot_schema(shots)


def test_documented_null_xg_cases_are_allowed() -> None:
    shots = sample_shots()
    shots.loc[0, "x"] = 40
    shots.loc[0, "xg"] = None
    validate_shot_schema(shots)


def test_unexpected_null_xg_is_rejected() -> None:
    shots = sample_shots()
    shots.loc[0, "xg"] = None
    with pytest.raises(ValueError, match="unexpected null"):
        validate_shot_schema(shots)
