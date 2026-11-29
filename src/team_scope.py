"""Manchester United match-scope utilities for the OpenPlay provider."""

from __future__ import annotations

from typing import Iterable

import pandas as pd


OPENPLAY_COMPETITION = "eng"
MANCHESTER_UNITED_TEAM_ID = 32
MANCHESTER_UNITED_PROVIDER_NAME = "Man Utd"
TARGET_SEASONS = ("1718", "1819", "1920", "2021", "2122", "2223", "2324", "2425", "2526")

REQUIRED_MATCH_COLUMNS = frozenset(
    {
        "match_id",
        "season",
        "date",
        "home_team_id",
        "home_team",
        "away_team_id",
        "away_team",
        "n_events",
        "n_shots",
        "in_v1_scope",
    }
)


def resolve_team_id(teams: pd.DataFrame, provider_name: str = MANCHESTER_UNITED_PROVIDER_NAME) -> int:
    """Resolve a provider team name to one stable team ID."""

    matches = teams[teams["team"].eq(provider_name)]
    if len(matches) != 1:
        raise ValueError(f"Expected one team row for {provider_name!r}, found {len(matches)}")
    return int(matches.iloc[0]["team_id"])


def validate_match_schema(matches: pd.DataFrame) -> None:
    """Validate the match fields required for scope filtering."""

    missing = sorted(REQUIRED_MATCH_COLUMNS.difference(matches.columns))
    if missing:
        raise ValueError(f"OpenPlay match table is missing columns: {missing}")


def filter_team_matches(matches: pd.DataFrame, team_id: int = MANCHESTER_UNITED_TEAM_ID) -> pd.DataFrame:
    """Return matches involving the selected team, preserving provider columns."""

    validate_match_schema(matches)
    scoped = matches[(matches["home_team_id"] == team_id) | (matches["away_team_id"] == team_id)]
    return scoped.sort_values(["season", "date", "match_id"]).reset_index(drop=True)


def summarize_team_matches(
    matches: pd.DataFrame, team_id: int = MANCHESTER_UNITED_TEAM_ID
) -> pd.DataFrame:
    """Summarize match count, event availability and shots by season."""

    scoped = filter_team_matches(matches, team_id)
    summary = (
        scoped.assign(has_events=scoped["n_events"].gt(0))
        .groupby("season", as_index=False)
        .agg(
            matches=("match_id", "size"),
            matches_with_events=("has_events", "sum"),
            shots=("n_shots", "sum"),
            in_scope=("in_v1_scope", "sum"),
        )
        .sort_values("season")
        .reset_index(drop=True)
    )
    summary["missing_event_matches"] = summary["matches"] - summary["matches_with_events"]
    return summary


def load_target_scope(seasons: Iterable[str] = TARGET_SEASONS) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load target Premier League metadata and return all matches plus United matches."""

    import openplay

    matches = openplay.matches(OPENPLAY_COMPETITION, list(seasons))
    validate_match_schema(matches)
    return matches, filter_team_matches(matches)
