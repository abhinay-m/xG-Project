# Player shooting and chance creation

`src/player_analysis.py` produces player-season shooting summaries and shot-based chance-creation summaries. Shooting includes shot volume, goals, xG, goals minus xG, conversion, xG per shot, and finishing ratio. Chance creation counts shots with a provider-assigned assisting player and sums their xG as a transparent shot-based xG-created proxy.

The generated outputs are `data/derived/player_shooting.parquet` and `data/derived/player_chance_creation.parquet`.
