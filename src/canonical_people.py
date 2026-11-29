"""Canonical player and manager dimensions derived from OpenPlay metadata."""

from __future__ import annotations

import re

import pandas as pd


PLAYER_COLUMNS = (
    "player_id",
    "source_name",
    "player",
    "preferred_position",
    "first_appearance",
    "last_appearance",
    "n_appearances",
    "n_starts",
    "minutes",
    "last_team",
    "teams",
)

MANAGER_COLUMNS = (
    "manager_id",
    "source_name",
    "manager",
    "first_match_date",
    "last_match_date",
    "matches_managed",
    "appointment_date",
    "departure_date",
    "status",
)


def _manager_key(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", str(name).casefold()).strip("-")
    return f"openplay-manager:{slug}"


def to_dim_player(players: pd.DataFrame) -> pd.DataFrame:
    """Map the provider player table into the canonical player dimension."""

    required = {"player_id", "player", "main_position", "first_match", "last_match"}
    missing = sorted(required.difference(players.columns))
    if missing:
        raise ValueError(f"OpenPlay player table is missing columns: {missing}")

    result = pd.DataFrame(
        {
            "player_id": players["player_id"],
            "source_name": "openplay",
            "player": players["player"],
            "preferred_position": players["main_position"],
            "first_appearance": pd.to_datetime(players["first_match"], errors="raise").dt.date,
            "last_appearance": pd.to_datetime(players["last_match"], errors="raise").dt.date,
            "n_appearances": players.get("n_appearances"),
            "n_starts": players.get("n_starts"),
            "minutes": players.get("minutes"),
            "last_team": players.get("last_team"),
            "teams": players.get("teams"),
        }
    )
    if result["player_id"].duplicated().any():
        raise ValueError("Player IDs must be unique")
    return result.loc[:, PLAYER_COLUMNS].reset_index(drop=True)


def to_dim_manager(matches: pd.DataFrame) -> pd.DataFrame:
    """Build a match-derived manager dimension.

    OpenPlay exposes manager names on each match, not appointment records. Dates
    and permanent/interim status therefore remain null/unclassified until the
    curated managerial reference table is added in the managerial-analysis step.
    """

    required = {"date", "home_manager", "away_manager"}
    missing = sorted(required.difference(matches.columns))
    if missing:
        raise ValueError(f"Match table is missing manager columns: {missing}")

    rows = []
    for side in ("home_manager", "away_manager"):
        manager_rows = matches[["date", side]].rename(columns={side: "manager"})
        rows.append(manager_rows.dropna(subset=["manager"]))
    managers = pd.concat(rows, ignore_index=True)
    managers["date"] = pd.to_datetime(managers["date"], errors="raise")
    result = (
        managers.groupby("manager", as_index=False)
        .agg(
            first_match_date=("date", "min"),
            last_match_date=("date", "max"),
            matches_managed=("date", "size"),
        )
        .assign(
            manager_id=lambda frame: frame["manager"].map(_manager_key),
            source_name="openplay",
            appointment_date=pd.NaT,
            departure_date=pd.NaT,
            status="unclassified",
        )
    )
    result["first_match_date"] = result["first_match_date"].dt.date
    result["last_match_date"] = result["last_match_date"].dt.date
    return result.loc[:, MANAGER_COLUMNS].sort_values("manager_id").reset_index(drop=True)
