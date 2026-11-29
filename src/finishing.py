"""Finishing-performance summaries from canonical shot facts."""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

import pandas as pd


REQUIRED_COLUMNS = ("xg", "is_goal", "canonical_shot_id")
METRIC_COLUMNS = (
    "shots", "goals", "xg", "goals_minus_xg", "observed_conversion",
    "expected_conversion", "finishing_ratio",
)


def aggregate_finishing(
    shots: pd.DataFrame,
    group_by: Sequence[str] = ("season",),
) -> pd.DataFrame:
    """Aggregate observed goals against provider expected goals.

    ``goals_minus_xg`` is the primary descriptive finishing residual. The
    ratio and conversion fields are returned as null when their denominator is
    zero rather than producing an infinite value.
    """

    missing = sorted(set(REQUIRED_COLUMNS).difference(shots.columns))
    if missing:
        raise ValueError(f"shots is missing columns: {missing}")
    missing_groups = sorted(set(group_by).difference(shots.columns))
    if missing_groups:
        raise ValueError(f"shots is missing grouping columns: {missing_groups}")
    if shots["canonical_shot_id"].duplicated().any():
        raise ValueError("canonical_shot_id values must be unique")

    grouped = (
        shots.groupby(list(group_by), dropna=False, sort=True)
        .agg(shots=("canonical_shot_id", "size"), goals=("is_goal", "sum"), xg=("xg", "sum"))
        .reset_index()
    )
    grouped["goals"] = grouped["goals"].astype(int)
    grouped["goals_minus_xg"] = grouped["goals"] - grouped["xg"]
    grouped["observed_conversion"] = grouped["goals"] / grouped["shots"]
    grouped["expected_conversion"] = grouped["xg"] / grouped["shots"]
    grouped["finishing_ratio"] = grouped["goals"] / grouped["xg"].where(grouped["xg"].ne(0))
    return grouped


def write_finishing_table(table: pd.DataFrame, path: str | Path) -> Path:
    """Write an analytical finishing table to Parquet."""

    missing = sorted(set(METRIC_COLUMNS).difference(table.columns))
    if missing:
        raise ValueError(f"finishing table is missing columns: {missing}")
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    table.to_parquet(output, index=False)
    return output
