"""Reconstruct match score state immediately before each shot."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.canonical_matches import season_label
from src.team_scope import OPENPLAY_COMPETITION, TARGET_SEASONS


EVENT_COLUMNS = (
    "match_id", "event_id", "event_id_sub", "expanded_minute", "minute",
    "second", "period", "team_id", "type", "is_goal", "q_GoalDisallowed",
    "q_OwnGoal",
)

SCORE_COLUMNS = (
    "score_home_before", "score_away_before", "team_score_before",
    "opponent_score_before", "game_state",
)


def _require_columns(frame: pd.DataFrame, columns: tuple[str, ...], name: str) -> None:
    missing = sorted(set(columns).difference(frame.columns))
    if missing:
        raise ValueError(f"{name} is missing columns: {missing}")


def reconstruct_score_state(
    events: pd.DataFrame,
    shots: pd.DataFrame,
    dim_match: pd.DataFrame,
) -> pd.DataFrame:
    """Attach the valid score immediately before each shot event.

    Events are ordered by provider elapsed time and event identifiers. The
    current shot event is excluded from the cumulative score, so a goal shot
    receives the score that existed before that goal.
    """

    _require_columns(events, EVENT_COLUMNS, "events")
    _require_columns(
        shots,
        ("source_match_id", "source_event_id", "source_event_sub_id", "team_id", "home_away", "opponent_id"),
        "shots",
    )
    _require_columns(dim_match, ("source_match_id", "home_team_id", "away_team_id"), "dim_match")

    event_frame = events.loc[:, EVENT_COLUMNS].copy().reset_index(drop=True)
    event_frame["second"] = event_frame["second"].fillna(0)
    event_frame["q_GoalDisallowed"] = event_frame["q_GoalDisallowed"].fillna(False)
    event_frame["q_OwnGoal"] = event_frame["q_OwnGoal"].fillna(False)
    event_frame["valid_goal"] = (
        event_frame["type"].eq("Goal")
        & event_frame["is_goal"].fillna(False)
        & ~event_frame["q_GoalDisallowed"]
    )
    event_frame = event_frame.merge(
        dim_match[["source_match_id", "home_team_id", "away_team_id"]],
        left_on="match_id", right_on="source_match_id", how="left", validate="many_to_one",
    )
    event_frame["home_goal"] = event_frame["valid_goal"] & (
        event_frame["team_id"].eq(event_frame["home_team_id"])
    )
    event_frame["away_goal"] = event_frame["valid_goal"] & (
        event_frame["team_id"].eq(event_frame["away_team_id"])
    )
    own_goal = event_frame["valid_goal"] & event_frame["q_OwnGoal"]
    event_frame.loc[own_goal, "home_goal"] = event_frame.loc[own_goal, "team_id"].eq(
        event_frame.loc[own_goal, "away_team_id"]
    )
    event_frame.loc[own_goal, "away_goal"] = event_frame.loc[own_goal, "team_id"].eq(
        event_frame.loc[own_goal, "home_team_id"]
    )
    event_frame = event_frame.sort_values(
        ["match_id", "expanded_minute", "second", "event_id", "event_id_sub"],
        kind="mergesort",
    )
    event_frame["score_home_before"] = event_frame.groupby("match_id")["home_goal"].cumsum().sub(event_frame["home_goal"].astype(int))
    event_frame["score_away_before"] = event_frame.groupby("match_id")["away_goal"].cumsum().sub(event_frame["away_goal"].astype(int))

    lookup = event_frame[[
        "match_id", "event_id", "event_id_sub", "score_home_before", "score_away_before",
    ]].drop_duplicates(["match_id", "event_id", "event_id_sub"], keep="first")
    result = shots.merge(
        lookup,
        left_on=["source_match_id", "source_event_id", "source_event_sub_id"],
        right_on=["match_id", "event_id", "event_id_sub"],
        how="left", validate="many_to_one",
    ).drop(columns=["match_id", "event_id", "event_id_sub"])
    if result[["score_home_before", "score_away_before"]].isna().any().any():
        raise ValueError("Some shots could not be matched to an event for score reconstruction")
    result["team_score_before"] = result["score_home_before"].where(
        result["home_away"].eq("home"), result["score_away_before"]
    )
    result["opponent_score_before"] = result["score_away_before"].where(
        result["home_away"].eq("home"), result["score_home_before"]
    )
    score_diff = result["team_score_before"] - result["opponent_score_before"]
    result["game_state"] = np.select(
        [score_diff.gt(0), score_diff.lt(0)], ["leading", "trailing"], default="drawing"
    )
    return result


def validate_final_scores(events: pd.DataFrame, dim_match: pd.DataFrame) -> pd.DataFrame:
    """Compare reconstructed valid-goal totals with the match dimension."""

    _require_columns(events, EVENT_COLUMNS, "events")
    _require_columns(
        dim_match,
        ("source_match_id", "home_team_id", "away_team_id", "home_score", "away_score"),
        "dim_match",
    )
    goals = events.loc[
        events["type"].eq("Goal")
        & events["is_goal"].fillna(False)
        & ~events["q_GoalDisallowed"].fillna(False),
        ["match_id", "team_id", "q_OwnGoal"],
    ].merge(
        dim_match[["source_match_id", "home_team_id", "away_team_id"]],
        left_on="match_id", right_on="source_match_id", how="left", validate="many_to_one",
    )
    goals["home_goal"] = goals["team_id"].eq(goals["home_team_id"])
    goals["away_goal"] = goals["team_id"].eq(goals["away_team_id"])
    own_goal = goals["q_OwnGoal"].fillna(False)
    goals.loc[own_goal, "home_goal"] = goals.loc[own_goal, "team_id"].eq(goals.loc[own_goal, "away_team_id"])
    goals.loc[own_goal, "away_goal"] = goals.loc[own_goal, "team_id"].eq(goals.loc[own_goal, "home_team_id"])
    counts = goals.groupby("match_id")[["home_goal", "away_goal"]].sum().reset_index()
    report = dim_match[["source_match_id", "home_score", "away_score"]].merge(
        counts, left_on="source_match_id", right_on="match_id", how="left"
    ).drop(columns="match_id")
    report["home_goal"] = report["home_goal"].fillna(0).astype(int)
    report["away_goal"] = report["away_goal"].fillna(0).astype(int)
    report["score_matches_events"] = (
        report["home_score"].eq(report["home_goal"])
        & report["away_score"].eq(report["away_goal"])
    )
    return report


def load_target_score_enriched_shots(
    fact_shots: pd.DataFrame,
    dim_match: pd.DataFrame,
    seasons: tuple[str, ...] = TARGET_SEASONS,
) -> pd.DataFrame:
    """Load event streams season-by-season and enrich target shots with score state."""

    import openplay

    event_columns = [
        "match_id", "event_id", "event_id_sub", "expanded_minute", "minute", "second",
        "period", "team_id", "type", "is_goal", "q_GoalDisallowed", "q_OwnGoal",
    ]
    season_frames: list[pd.DataFrame] = []
    for provider_season in seasons:
        shots = fact_shots[fact_shots["season"].eq(season_label(provider_season))].copy()
        if shots.empty:
            continue
        events = openplay.events(OPENPLAY_COMPETITION, provider_season, columns=event_columns)
        events = events[events["match_id"].isin(shots["source_match_id"])]
        season_frames.append(reconstruct_score_state(events, shots, dim_match))
    if not season_frames:
        return fact_shots.copy()
    return pd.concat(season_frames, ignore_index=True)
