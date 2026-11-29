"""Shot-location zones and geometry validation."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


REQUIRED_COLUMNS = ("x_coordinate", "y_coordinate", "distance_m", "visible_angle")


def add_shot_location_features(shots: pd.DataFrame) -> pd.DataFrame:
    """Add canonical location zones and independently calculated geometry."""

    missing = sorted(set(REQUIRED_COLUMNS).difference(shots.columns))
    if missing:
        raise ValueError(f"shots is missing columns: {missing}")
    result = shots.copy()
    x_m = (100 - result["x_coordinate"]) / 100 * 105
    y_m = (result["y_coordinate"] - 50) / 100 * 68
    result["computed_distance_m"] = np.hypot(x_m, y_m)

    left_post = np.column_stack((-x_m, 3.66 - y_m))
    right_post = np.column_stack((-x_m, -3.66 - y_m))
    cosine = (left_post * right_post).sum(axis=1) / (
        np.linalg.norm(left_post, axis=1) * np.linalg.norm(right_post, axis=1)
    )
    result["computed_visible_angle"] = np.arccos(np.clip(cosine, -1, 1))
    result["distance_error_m"] = (result["computed_distance_m"] - result["distance_m"]).abs()
    result["angle_error_rad"] = (result["computed_visible_angle"] - result["visible_angle"]).abs()
    result["geometry_valid"] = result["distance_error_m"].le(0.01) & result["angle_error_rad"].le(0.001)

    in_small_box = (x_m <= 5.5) & (y_m.abs() <= 28.5)
    in_penalty_box = (x_m <= 16.5) & (y_m.abs() <= 17.5)
    result["location_area"] = np.select(
        [in_small_box, in_penalty_box], ["six_yard_box", "penalty_box"], default="outside_box"
    )
    result["location_lane"] = np.select(
        [y_m.lt(-8), y_m.gt(8)], ["right", "left"], default="centre"
    )
    result["location_zone"] = result["location_area"] + "_" + result["location_lane"]
    return result


def write_shot_location_table(table: pd.DataFrame, path: str | Path) -> Path:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    table.to_parquet(output, index=False)
    return output
