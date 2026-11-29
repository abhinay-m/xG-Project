"""Player shooting and shot-based chance-creation analysis."""

from __future__ import annotations

from pathlib import Path

import pandas as pd


SHOT_COLUMNS = ("player_id", "player", "season", "canonical_shot_id", "xg", "is_goal")
ASSIST_COLUMNS = ("assisting_player_id", "assisting_player", "season", "canonical_shot_id", "xg", "is_goal")


def player_shooting(shots: pd.DataFrame, group_by: tuple[str, ...] = ("season", "player_id", "player")) -> pd.DataFrame:
    missing = sorted(set(SHOT_COLUMNS).difference(shots.columns))
    if missing:
        raise ValueError(f"shots is missing columns: {missing}")
    selected = shots[shots["player_id"].notna()].copy()
    result = selected.groupby(list(group_by), dropna=False, sort=True).agg(
        shots=("canonical_shot_id", "size"),
        goals=("is_goal", "sum"),
        xg=("xg", "sum"),
    ).reset_index()
    result["goals"] = result["goals"].astype(int)
    result["goals_minus_xg"] = result["goals"] - result["xg"]
    result["observed_conversion"] = result["goals"] / result["shots"]
    result["xg_per_shot"] = result["xg"] / result["shots"]
    result["finishing_ratio"] = result["goals"] / result["xg"].where(result["xg"].ne(0))
    return result


def player_chance_creation(shots: pd.DataFrame) -> pd.DataFrame:
    missing = sorted(set(ASSIST_COLUMNS).difference(shots.columns))
    if missing:
        raise ValueError(f"shots is missing columns: {missing}")
    assisted = shots[shots["assisting_player_id"].notna()].copy()
    result = assisted.groupby(
        ["season", "assisting_player_id", "assisting_player"], dropna=False, sort=True
    ).agg(
        assisted_shots=("canonical_shot_id", "size"),
        assisted_goals=("is_goal", "sum"),
        xg_created=("xg", "sum"),
    ).reset_index()
    result["assisted_goals"] = result["assisted_goals"].astype(int)
    result["xg_per_assisted_shot"] = result["xg_created"] / result["assisted_shots"]
    return result


def write_player_table(table: pd.DataFrame, path: str | Path) -> Path:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    table.to_parquet(output, index=False)
    return output
