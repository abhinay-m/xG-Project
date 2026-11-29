"""Calibration and uncertainty summaries for shot-level xG."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from statistics import NormalDist


def _wilson_interval(successes: pd.Series, trials: pd.Series, confidence: float) -> tuple[pd.Series, pd.Series]:
    z = NormalDist().inv_cdf(0.5 + confidence / 2)
    n = trials.astype(float)
    p = successes.astype(float) / n
    denominator = 1 + z**2 / n
    centre = (p + z**2 / (2 * n)) / denominator
    margin = z * np.sqrt((p * (1 - p) + z**2 / (4 * n)) / n) / denominator
    return centre - margin, centre + margin


def calibration_table(shots: pd.DataFrame, bins: int = 10, confidence: float = 0.95) -> pd.DataFrame:
    required = {"xg", "is_goal", "canonical_shot_id"}
    missing = sorted(required.difference(shots.columns))
    if missing:
        raise ValueError(f"shots is missing columns: {missing}")
    result = shots[["xg", "is_goal", "canonical_shot_id"]].dropna().copy()
    result["xg_bin"] = pd.cut(result["xg"].clip(0, 1), bins=np.linspace(0, 1, bins + 1), include_lowest=True)
    table = result.groupby("xg_bin", observed=False).agg(
        shots=("canonical_shot_id", "size"), goals=("is_goal", "sum"),
        mean_xg=("xg", "mean"), expected_goals=("xg", "sum"),
    ).reset_index()
    table["xg_bin"] = table["xg_bin"].astype(str)
    table["observed_rate"] = table["goals"] / table["shots"].where(table["shots"].ne(0))
    table["expected_rate"] = table["expected_goals"] / table["shots"].where(table["shots"].ne(0))
    table["calibration_gap"] = table["observed_rate"] - table["expected_rate"]
    table["brier_score"] = ((result["is_goal"].astype(float) - result["xg"]) ** 2).mean()
    table["ci_low"], table["ci_high"] = _wilson_interval(table["goals"].astype(float), table["shots"].astype(float).replace(0, np.nan), confidence)
    return table


def finishing_uncertainty(shots: pd.DataFrame, group_by: tuple[str, ...] = ("season",), confidence: float = 0.95) -> pd.DataFrame:
    required = {"is_goal", "canonical_shot_id", *group_by}
    missing = sorted(required.difference(shots.columns))
    if missing:
        raise ValueError(f"shots is missing columns: {missing}")
    table = shots.groupby(list(group_by), as_index=False).agg(
        shots=("canonical_shot_id", "size"), goals=("is_goal", "sum"),
    )
    table["observed_conversion"] = table["goals"] / table["shots"]
    table["ci_low"], table["ci_high"] = _wilson_interval(table["goals"], table["shots"], confidence)
    return table


def write_calibration_table(table: pd.DataFrame, path: str | Path) -> Path:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    table.to_parquet(output, index=False)
    return output
