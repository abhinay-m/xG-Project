"""Exposure-adjusted analysis of leading, drawing and trailing states."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


GOAL_COLUMNS = (
    "match_id", "event_id", "event_id_sub", "expanded_minute", "second",
    "team_id", "type", "is_goal", "q_GoalDisallowed", "q_OwnGoal",
)


def state_exposure(
    events: pd.DataFrame,
    dim_match: pd.DataFrame,
    team_id: int,
) -> pd.DataFrame:
    """Calculate match-seconds spent by the selected team in each score state."""

    missing = sorted(set(GOAL_COLUMNS).difference(events.columns))
    if missing:
        raise ValueError(f"events is missing columns: {missing}")
    missing = sorted(set(("source_match_id", "season", "home_team_id", "away_team_id", "match_duration_minutes")).difference(dim_match.columns))
    if missing:
        raise ValueError(f"dim_match is missing columns: {missing}")

    matches = dim_match[["source_match_id", "season", "home_team_id", "away_team_id", "match_duration_minutes"]].copy()
    goals = events.loc[
        events["type"].eq("Goal")
        & events["is_goal"].fillna(False)
        & ~events["q_GoalDisallowed"].fillna(False),
        list(GOAL_COLUMNS),
    ].drop_duplicates(["match_id", "event_id", "event_id_sub"])
    goals = goals.merge(
        matches[["source_match_id", "home_team_id", "away_team_id"]],
        left_on="match_id", right_on="source_match_id", how="inner", validate="many_to_one",
    )
    goals["home_goal"] = goals["team_id"].eq(goals["home_team_id"])
    goals["away_goal"] = goals["team_id"].eq(goals["away_team_id"])
    own_goal = goals["q_OwnGoal"].fillna(False)
    goals.loc[own_goal, "home_goal"] = goals.loc[own_goal, "team_id"].eq(goals.loc[own_goal, "away_team_id"])
    goals.loc[own_goal, "away_goal"] = goals.loc[own_goal, "team_id"].eq(goals.loc[own_goal, "home_team_id"])
    goals["at_second"] = goals["expanded_minute"] * 60 + goals["second"].fillna(0)

    rows: list[dict[str, object]] = []
    for match in matches.itertuples(index=False):
        match_goals = goals[goals["match_id"].eq(match.source_match_id)].sort_values("at_second")
        home_score = 0
        away_score = 0
        previous = 0
        for goal in match_goals.itertuples(index=False):
            state = "leading" if (home_score - away_score) * (1 if match.home_team_id == team_id else -1) > 0 else "trailing" if (home_score - away_score) * (1 if match.home_team_id == team_id else -1) < 0 else "drawing"
            rows.append({"source_match_id": match.source_match_id, "season": match.season, "game_state": state, "exposure_seconds": max(0, goal.at_second - previous)})
            home_score += int(goal.home_goal)
            away_score += int(goal.away_goal)
            previous = goal.at_second
        state = "leading" if (home_score - away_score) * (1 if match.home_team_id == team_id else -1) > 0 else "trailing" if (home_score - away_score) * (1 if match.home_team_id == team_id else -1) < 0 else "drawing"
        rows.append({"source_match_id": match.source_match_id, "season": match.season, "game_state": state, "exposure_seconds": max(0, int(match.match_duration_minutes) * 60 - previous)})
    exposure = pd.DataFrame(rows)
    return exposure.groupby(["source_match_id", "season", "game_state"], as_index=False)["exposure_seconds"].sum()


def aggregate_game_state(shots: pd.DataFrame, exposure: pd.DataFrame) -> pd.DataFrame:
    """Combine shot facts with state exposure and return per-90 metrics."""

    required_shots = {"source_match_id", "season", "game_state", "canonical_shot_id", "xg", "is_goal"}
    required_exposure = {"source_match_id", "game_state", "exposure_seconds"}
    missing = sorted(required_shots.difference(shots.columns))
    if missing:
        raise ValueError(f"shots is missing columns: {missing}")
    missing = sorted(required_exposure.difference(exposure.columns))
    if missing:
        raise ValueError(f"exposure is missing columns: {missing}")
    grouped = shots.groupby(["season", "game_state"], as_index=False).agg(
        shots=("canonical_shot_id", "size"), goals=("is_goal", "sum"), xg=("xg", "sum"), matches=("source_match_id", "nunique")
    )
    state_totals = exposure.groupby(["season", "game_state"], as_index=False)["exposure_seconds"].sum()
    result = grouped.merge(state_totals, on=["season", "game_state"], how="left", validate="many_to_one")
    result["exposure_minutes"] = result["exposure_seconds"] / 60
    result["shots_per_90"] = result["shots"] / (result["exposure_seconds"] / 5400)
    result["xg_per_90"] = result["xg"] / (result["exposure_seconds"] / 5400)
    result["goals_per_90"] = result["goals"] / (result["exposure_seconds"] / 5400)
    result["shot_share"] = result["shots"] / result.groupby("season")["shots"].transform("sum")
    return result


def write_game_state_table(table: pd.DataFrame, path: str | Path) -> Path:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    table.to_parquet(output, index=False)
    return output
