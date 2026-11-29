# Exposure-adjusted game-state analysis

`src/game_state_analysis.py` calculates the match time United spent drawing,
leading, or trailing from valid goal events. It then reports shots, xG, and
goals per 90 minutes for each state, alongside seasonal shot share.

The state exposure uses expanded provider minutes so stoppage time is included.
Disallowed goals are excluded and own goals credit the opposing side. The
generated output is `data/derived/game_state_by_season.parquet`.
