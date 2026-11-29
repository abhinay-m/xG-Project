"""Canonical match dimension derived from OpenPlay match metadata."""

from __future__ import annotations

import pandas as pd

from src.team_scope import validate_match_schema


CANONICAL_MATCH_COLUMNS = (
    "canonical_match_id",
    "source_name",
    "source_match_id",
    "match_date",
    "season",
    "competition_code",
    "competition",
    "home_team_id",
    "home_team",
    "away_team_id",
    "away_team",
    "home_score",
    "away_score",
    "home_score_90",
    "away_score_90",
    "home_ht_score",
    "away_ht_score",
    "venue",
    "home_manager",
    "away_manager",
    "extra_time",
    "penalty_shootout",
    "match_duration_minutes",
    "n_events",
    "n_shots",
    "n_own_goals_in_events",
    "coverage_status",
    "score_validation_status",
    "xg_model",
    "source_url",
)


def season_label(season_code: str) -> str:
    """Convert OpenPlay's two-year code to football-season notation."""

    code = str(season_code)
    if len(code) != 4 or not code.isdigit():
        raise ValueError(f"Invalid OpenPlay season code: {season_code!r}")
    start = int(code[:2])
    end = int(code[2:])
    start_year = 2000 + start if start < 50 else 1900 + start
    end_year = 2000 + end if end < 50 else 1900 + end
    return f"{start_year}/{str(end_year)[-2:]}"


def to_dim_match(matches: pd.DataFrame) -> pd.DataFrame:
    """Transform provider match metadata into the canonical ``dim_match`` table."""

    validate_match_schema(matches)
    result = pd.DataFrame(
        {
            "canonical_match_id": "openplay:" + matches["match_id"].astype(str),
            "source_name": "openplay",
            "source_match_id": matches["match_id"],
            "match_date": pd.to_datetime(matches["date"], errors="raise").dt.date,
            "season": matches["season"].map(season_label),
            "competition_code": matches["comp"],
            "competition": matches["competition"],
            "home_team_id": matches["home_team_id"],
            "home_team": matches["home_team"],
            "away_team_id": matches["away_team_id"],
            "away_team": matches["away_team"],
            "home_score": matches["home_score"],
            "away_score": matches["away_score"],
            "home_score_90": matches["home_score_90"],
            "away_score_90": matches["away_score_90"],
            "home_ht_score": matches["home_ht_score"],
            "away_ht_score": matches["away_ht_score"],
            "venue": matches["venue"],
            "home_manager": matches["home_manager"],
            "away_manager": matches["away_manager"],
            "extra_time": matches["extra_time"],
            "penalty_shootout": matches["penalty_shootout"],
            "match_duration_minutes": matches["expanded_max_minute"],
            "n_events": matches["n_events"],
            "n_shots": matches["n_shots"],
            "n_own_goals_in_events": matches["n_own_goals_in_events"],
            "coverage_status": matches["n_events"].gt(0).map(
                {True: "complete_events", False: "missing_events"}
            ),
            "score_validation_status": matches["score_matches_events"].map(
                {True: "validated", False: "mismatch_or_unavailable"}
            ),
            "xg_model": matches["xg_model"],
            "source_url": matches["url"],
        }
    )
    if result["canonical_match_id"].duplicated().any():
        raise ValueError("Canonical match IDs must be unique")
    return result.loc[:, CANONICAL_MATCH_COLUMNS].reset_index(drop=True)
