"""Managerial and Premier League benchmarking summaries."""

from __future__ import annotations

from pathlib import Path

import pandas as pd


def manager_performance(shots: pd.DataFrame) -> pd.DataFrame:
    required = {"season", "manager", "canonical_shot_id", "canonical_match_id", "xg", "is_goal"}
    missing = sorted(required.difference(shots.columns))
    if missing:
        raise ValueError(f"shots is missing columns: {missing}")
    selected = shots[shots["manager"].notna()].copy()
    result = selected.groupby(["season", "manager"], as_index=False).agg(
        matches=("canonical_match_id", "nunique"),
        shots=("canonical_shot_id", "size"),
        goals=("is_goal", "sum"),
        xg=("xg", "sum"),
    )
    result["goals"] = result["goals"].astype(int)
    result["goals_minus_xg"] = result["goals"] - result["xg"]
    result["xg_per_match"] = result["xg"] / result["matches"]
    result["goals_per_match"] = result["goals"] / result["matches"]
    return result.sort_values(["season", "xg"], ascending=[True, False]).reset_index(drop=True)


def premier_league_team_benchmark(shots: pd.DataFrame, matches: pd.DataFrame, united_id: int = 32) -> pd.DataFrame:
    required_shots = {"comp", "season", "match_id", "team_id", "team", "xg", "is_goal"}
    required_matches = {"comp", "season", "match_id", "home_team_id", "away_team_id"}
    missing = sorted(required_shots.difference(shots.columns))
    if missing:
        raise ValueError(f"shots is missing columns: {missing}")
    missing = sorted(required_matches.difference(matches.columns))
    if missing:
        raise ValueError(f"matches is missing columns: {missing}")
    league_shots = shots[shots["comp"].eq("eng")].copy()
    shot_summary = league_shots.groupby(["season", "team_id", "team"], as_index=False).agg(
        shots=("match_id", "size"), goals=("is_goal", "sum"), xg=("xg", "sum"),
    )
    league_matches = matches[matches["comp"].eq("eng")]
    home = league_matches[["season", "match_id", "home_team_id"]].rename(columns={"home_team_id": "team_id"})
    away = league_matches[["season", "match_id", "away_team_id"]].rename(columns={"away_team_id": "team_id"})
    match_counts = pd.concat([home, away], ignore_index=True).drop_duplicates().groupby(["season", "team_id"], as_index=False).agg(matches=("match_id", "nunique"))
    result = shot_summary.merge(match_counts, on=["season", "team_id"], how="left", validate="many_to_one")
    result["goals"] = result["goals"].astype(int)
    result["goals_minus_xg"] = result["goals"] - result["xg"]
    result["shots_per_match"] = result["shots"] / result["matches"]
    result["xg_per_match"] = result["xg"] / result["matches"]
    result["goals_per_match"] = result["goals"] / result["matches"]
    result["is_manchester_united"] = result["team_id"].eq(united_id)
    result["xg_rank"] = result.groupby("season")["xg_per_match"].rank(method="min", ascending=False).astype(int)
    result["xg_percentile"] = result.groupby("season")["xg_per_match"].rank(pct=True)
    return result.sort_values(["season", "xg_rank"]).reset_index(drop=True)


def write_context_table(table: pd.DataFrame, path: str | Path) -> Path:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    table.to_parquet(output, index=False)
    return output
