# Project checklist

Work through these items in order. Keep only one unchecked item active at a time.

## Foundation

- [x] Confirm PRD and project scope.
- [x] Initialize Git repository and push layered scaffold commits.
- [x] Verify local tools and create the project Python environment.
- [x] Install and verify the required Python dependencies.
- [x] Inspect OpenPlay package/API, coverage, schema and licensing.
- [x] Add OpenPlay sample ingestion and schema validation.

## Step 1 - Match and team scope

- [x] Load OpenPlay match metadata for Manchester United.
- [x] Identify Manchester United's stable team identifier.
- [x] Verify all Manchester United Premier League matches for 2017/18-2025/26.
- [x] Record missing matches and competition coverage gaps.
- [x] Add match-level tests and commit the feature.

## Step 2 - Canonical data layer

- [x] Build the canonical `dim_match` table.
- [x] Build the canonical `dim_player` and `dim_manager` tables.
- [x] Build the canonical `fact_shots` table for Manchester United.
- [x] Preserve provider IDs, source model and provenance metadata.
- [x] Add Parquet output and reproducibility checks.

## Step 3 - Score and game state

- [x] Load the full event stream for selected matches.
- [x] Reconstruct scores immediately before each shot.
- [x] Handle own goals, disallowed goals, shootouts, stoppage time and extra time.
- [x] Validate reconstructed scores against match records.
- [x] Add leading/drawing/trailing features and tests.

## Step 4 - Analytical modules

- [x] Finishing performance.
- [ ] Exposure-adjusted game-state analysis.
- [ ] Shot-location zones and geometry validation.
- [ ] Player shooting and chance-creation analysis.
- [ ] Managerial-spell comparison.
- [ ] Premier League benchmarking.

## Step 5 - Presentation

- [ ] Build analytical tables before UI work.
- [ ] Add Plotly charts and shot maps.
- [ ] Build the Streamlit dashboard.
- [ ] Add calibration analysis and uncertainty displays.
- [ ] Run end-to-end validation and document limitations.
