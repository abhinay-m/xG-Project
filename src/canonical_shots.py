"""Canonical Manchester United shot fact table."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

import pandas as pd

from src.canonical_matches import season_label, to_dim_match
from src.openplay_ingest import to_canonical_shots, validate_shot_schema
from src.team_scope import MANCHESTER_UNITED_TEAM_ID, OPENPLAY_COMPETITION, TARGET_SEASONS


FACT_SHOT_COLUMNS = (
    "canonical_shot_id",
    "canonical_match_id",
    "source_name",
    "source_model",
    "source_match_id",
    "source_event_id",
    "source_event_sub_id",
    "source_url",
    "match_date",
    "season",
    "competition_code",
    "competition",
    "team_id",
    "team",
    "opponent_id",
    "opponent",
    "home_away",
    "venue",
    "manager",
    "player_id",
    "player",
    "preferred_position",
    "assisting_player_id",
    "assisting_player",
    "period",
    "minute",
    "second",
    "elapsed_seconds",
    "x_coordinate",
    "y_coordinate",
    "distance_m",
    "visible_angle",
    "outcome",
    "xg",
    "is_goal",
    "is_own_goal",
    "is_blocked",
    "is_penalty",
    "is_shootout",
    "is_disallowed",
    "body_part",
    "play_pattern",
    "shot_zone",
)


def to_fact_shots(
    shots: pd.DataFrame,
    dim_match: pd.DataFrame,
    dim_player: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Build the canonical shot fact table for one or more provider files."""

    validate_shot_schema(shots)
    shots = shots.reset_index(drop=True)
    if dim_match["source_match_id"].duplicated().any():
        raise ValueError("dim_match source_match_id values must be unique")

    base = to_canonical_shots(shots).rename(
        columns={"competition": "competition_code", "team": "team"}
    )
    base["canonical_shot_id"] = (
        "openplay:"
        + shots["match_id"].astype(str)
        + ":"
        + shots["event_id"].astype(str)
        + ":"
        + shots["event_id_sub"].astype(str)
    )
    base["canonical_match_id"] = "openplay:" + shots["match_id"].astype(str)
    base["season"] = shots["season"].map(season_label)
    base["opponent_id"] = shots["opponent_id"]
    base["home_away"] = shots["is_home"].map({True: "home", False: "away"})
    base["elapsed_seconds"] = shots["expanded_minute"] * 60 + shots["second"]

    match_context = dim_match[
        [
            "source_match_id",
            "match_date",
            "competition",
            "home_team_id",
            "home_team",
            "away_team_id",
            "away_team",
            "venue",
            "home_manager",
            "away_manager",
            "source_url",
        ]
    ].copy()
    enriched = base.merge(
        match_context,
        left_on="source_match_id",
        right_on="source_match_id",
        how="left",
        validate="many_to_one",
    )
    enriched["opponent"] = enriched["away_team"].where(
        enriched["home_away"].eq("home"), enriched["home_team"]
    )
    enriched["manager"] = enriched["home_manager"].where(
        enriched["home_away"].eq("home"), enriched["away_manager"]
    )
    result = enriched.loc[:, [
        "canonical_shot_id", "canonical_match_id", "source_name", "source_model",
        "source_match_id", "source_event_id", "source_event_sub_id", "source_url",
        "match_date",
        "season", "competition_code", "competition", "team_id", "team", "opponent_id",
        "opponent", "home_away", "venue", "manager", "player_id", "player",
        "assisting_player_id", "assisting_player", "period", "minute", "second",
        "elapsed_seconds", "x_coordinate", "y_coordinate", "distance_m", "visible_angle",
        "outcome", "xg", "is_goal", "is_own_goal", "is_blocked", "is_penalty",
        "is_shootout", "is_disallowed", "body_part", "play_pattern", "shot_zone",
    ]].copy()
    result["preferred_position"] = pd.NA
    if dim_player is not None:
        required_player_columns = {"player_id", "preferred_position"}
        missing_player_columns = sorted(required_player_columns.difference(dim_player.columns))
        if missing_player_columns:
            raise ValueError(f"dim_player is missing columns: {missing_player_columns}")
        positions = dim_player[["player_id", "preferred_position"]].drop_duplicates("player_id")
        result = result.drop(columns=["preferred_position"]).merge(
            positions, on="player_id", how="left", validate="many_to_one"
        )
    if result["canonical_shot_id"].duplicated().any():
        raise ValueError("Canonical shot IDs must be unique")
    return result.loc[:, FACT_SHOT_COLUMNS].reset_index(drop=True)


def load_target_fact_shots(seasons: Iterable[str] = TARGET_SEASONS) -> pd.DataFrame:
    """Download/load target Premier League shots and filter to Manchester United."""

    import openplay

    season_list = list(seasons)
    shots = openplay.shots(OPENPLAY_COMPETITION, season_list)
    united_shots = shots[shots["team_id"].eq(MANCHESTER_UNITED_TEAM_ID)].copy()
    matches = openplay.matches(OPENPLAY_COMPETITION, season_list)
    dim_match = to_dim_match(matches)
    return to_fact_shots(united_shots, dim_match)


def write_fact_shots(fact_shots: pd.DataFrame, path: str | Path) -> Path:
    """Write a fact table to Parquet after validating its required columns."""

    missing = sorted(set(FACT_SHOT_COLUMNS).difference(fact_shots.columns))
    if missing:
        raise ValueError(f"fact_shots is missing columns: {missing}")
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    fact_shots.to_parquet(output, index=False)
    return output
