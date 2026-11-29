"""OpenPlay ingestion and schema validation utilities."""

from __future__ import annotations

import argparse
from typing import Iterable

import pandas as pd


REQUIRED_SHOT_COLUMNS = frozenset(
    {
        "comp",
        "season",
        "match_id",
        "event_id",
        "event_id_sub",
        "period",
        "minute",
        "second",
        "team_id",
        "team",
        "player_id",
        "player",
        "result",
        "is_goal",
        "is_own_goal",
        "is_blocked",
        "is_penalty",
        "is_shootout",
        "is_disallowed",
        "x",
        "y",
        "distance_m",
        "visible_angle",
        "xg",
        "xg_model",
    }
)

REQUIRED_COVERAGE_COLUMNS = frozenset(
    {
        "comp",
        "competition",
        "season",
        "matches_played",
        "matches_with_events",
        "gaps",
        "coverage_pct",
        "matches_with_data_issues",
    }
)


def validate_shot_schema(shots: pd.DataFrame) -> None:
    """Raise ``ValueError`` when an OpenPlay shot table is structurally invalid."""

    missing = sorted(REQUIRED_SHOT_COLUMNS.difference(shots.columns))
    if missing:
        raise ValueError(f"OpenPlay shot table is missing columns: {missing}")

    if shots.empty:
        raise ValueError("OpenPlay shot table is empty")

    for column in ("xg", "x", "y", "distance_m", "visible_angle"):
        if not pd.api.types.is_numeric_dtype(shots[column]):
            raise TypeError(f"OpenPlay column {column!r} must be numeric")

    null_xg = shots["xg"].isna()
    documented_null_xg = shots["is_own_goal"] | (shots["x"] < 50)
    if (null_xg & ~documented_null_xg).any():
        raise ValueError(
            "OpenPlay xg contains unexpected null values outside own goals or the own half"
        )

    if ((shots["x"] < 0) | (shots["x"] > 100)).any():
        raise ValueError("OpenPlay x coordinates must be between 0 and 100")
    if ((shots["y"] < 0) | (shots["y"] > 100)).any():
        raise ValueError("OpenPlay y coordinates must be between 0 and 100")


def validate_coverage_schema(coverage: pd.DataFrame) -> None:
    """Raise ``ValueError`` when a coverage report is structurally invalid."""

    missing = sorted(REQUIRED_COVERAGE_COLUMNS.difference(coverage.columns))
    if missing:
        raise ValueError(f"OpenPlay coverage table is missing columns: {missing}")
    if ((coverage["coverage_pct"] < 0) | (coverage["coverage_pct"] > 100)).any():
        raise ValueError("OpenPlay coverage_pct must be between 0 and 100")


def load_shots(comp: str, season: str, *, sample_rows: int | None = None) -> pd.DataFrame:
    """Load and validate OpenPlay shots for one competition-season.

    ``sample_rows`` limits the returned frame after the provider file has been
    read. It is intended for schema inspection, not memory reduction during
    download; the provider package handles the local Parquet read.
    """

    import openplay

    shots = openplay.shots(comp, season)
    validate_shot_schema(shots)
    if sample_rows is not None:
        if sample_rows < 1:
            raise ValueError("sample_rows must be at least 1")
        shots = shots.head(sample_rows).copy()
    return shots


def load_coverage(comp: str, seasons: Iterable[str] | str) -> pd.DataFrame:
    """Load and validate coverage metadata without downloading event data."""

    import openplay

    coverage = openplay.coverage_report(comp, seasons, warn=False)
    validate_coverage_schema(coverage)
    return coverage


def to_canonical_shots(shots: pd.DataFrame) -> pd.DataFrame:
    """Map verified OpenPlay fields into the project's canonical shot schema."""

    validate_shot_schema(shots)
    canonical = pd.DataFrame(
        {
            "source_name": "openplay",
            "source_model": shots["xg_model"],
            "source_match_id": shots["match_id"],
            "source_event_id": shots["event_id"],
            "source_event_sub_id": shots["event_id_sub"],
            "competition": shots["comp"],
            "season": shots["season"],
            "team_id": shots["team_id"],
            "team": shots["team"],
            "player_id": shots["player_id"],
            "player": shots["player"],
            "period": shots["period"],
            "minute": shots["minute"],
            "second": shots["second"],
            "x_coordinate": shots["x"],
            "y_coordinate": shots["y"],
            "distance_m": shots["distance_m"],
            "visible_angle": shots["visible_angle"],
            "outcome": shots["result"],
            "xg": shots["xg"],
            "is_goal": shots["is_goal"],
            "is_own_goal": shots["is_own_goal"],
            "is_blocked": shots["is_blocked"],
            "is_penalty": shots["is_penalty"],
            "is_shootout": shots["is_shootout"],
            "is_disallowed": shots["is_disallowed"],
            "assisting_player_id": shots.get("assist_player_id"),
            "assisting_player": shots.get("assist_player"),
            "assist_type": shots.get("assist_type"),
            "body_part": shots.get("body_part"),
            "play_pattern": shots.get("play_pattern"),
            "shot_zone": shots.get("shot_zone"),
        }
    )
    return canonical.reset_index(drop=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--comp", default="eng")
    parser.add_argument("--season", default="2425")
    parser.add_argument("--rows", type=int, default=5)
    args = parser.parse_args()

    coverage = load_coverage(args.comp, args.season)
    shots = load_shots(args.comp, args.season, sample_rows=args.rows)
    canonical = to_canonical_shots(shots)
    print(coverage.to_string(index=False))
    print(canonical.to_string(index=False))


if __name__ == "__main__":
    main()
