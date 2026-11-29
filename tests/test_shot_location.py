import pandas as pd

from src.shot_location import add_shot_location_features, write_shot_location_table


def test_location_geometry_matches_provider_fields() -> None:
    shots = pd.DataFrame({
        "x_coordinate": [92.6], "y_coordinate": [53.2],
        "distance_m": [8.068947], "visible_angle": [0.832919],
    })
    result = add_shot_location_features(shots)
    assert bool(result.loc[0, "geometry_valid"])
    assert result.loc[0, "location_area"] == "penalty_box"
    assert result.loc[0, "location_lane"] == "centre"


def test_location_table_round_trips(tmp_path) -> None:
    shots = pd.DataFrame({
        "x_coordinate": [77.2], "y_coordinate": [52.2],
        "distance_m": [23.9867], "visible_angle": [0.302279],
    })
    table = add_shot_location_features(shots)
    output = write_shot_location_table(table, tmp_path / "shot_location.parquet")
    assert bool(pd.read_parquet(output).loc[0, "geometry_valid"])
