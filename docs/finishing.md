# Finishing performance

`src/finishing.py` summarizes observed goals against provider xG. The primary residual is `goals_minus_xg`; it also reports observed conversion, expected conversion, and the goals-to-xG finishing ratio. Aggregation defaults to season and can be grouped by any existing shot-fact dimensions such as player, manager, or game state.

The generated season-level output is `data/derived/finishing_by_season.parquet` and is intentionally ignored by Git. It is reproducible from `data/processed/fact_shots_with_score_state.parquet`.
