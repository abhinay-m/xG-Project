# Managerial and league context

`src/context_analysis.py` adds two contextual analytical tables:

- `manager_performance.parquet` compares shot volume, xG, goals, and goals minus xG by season and match-listed manager. These are match-derived manager groupings; appointment, departure, and interim status are not inferred from provider match data.
- `premier_league_team_benchmark.parquet` compares every Premier League team with shot volume, xG, goals, per-match rates, United flag, xG rank, and xG percentile.
