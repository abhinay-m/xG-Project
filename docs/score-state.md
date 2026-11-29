# Score state reconstruction

`src/score_state.py` reconstructs the score immediately before each shot from the OpenPlay event stream. It orders events by provider elapsed time and event identifiers, excludes the current shot event from the cumulative score, ignores disallowed goals, and reverses the scoring side for own goals.

Verified nine-season output:

- 4,900 shots across 342 Manchester United matches.
- No shots failed to match an event key.
- 2,267 shots while drawing, 1,437 while leading, and 1,196 while trailing.
- The score-enriched Parquet output is `data/processed/fact_shots_with_score_state.parquet`.
- A complete 2024/25 Premier League validation matched all 380 match scores to valid event goals.

OpenPlay can reuse an event identifier for more than one descriptive event row. The transform therefore deduplicates the lookup key after ordering events, while preserving the provider identifiers in the shot fact table.
