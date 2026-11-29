# Calibration and uncertainty

`src/calibration.py` produces xG reliability bins containing observed goals,
expected goals, calibration gaps, Brier score, and Wilson confidence intervals.
It also provides grouped finishing-conversion intervals for player and season
comparisons. These intervals are descriptive binomial uncertainty bands; they
do not incorporate provider-model uncertainty or selection effects.

The generated outputs are `data/derived/xg_calibration.parquet` and
`data/derived/finishing_uncertainty.parquet`.
