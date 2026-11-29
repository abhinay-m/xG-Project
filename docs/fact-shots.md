# Canonical shot facts

The canonical shot fact layer is built by `src/canonical_shots.py` from the OpenPlay Premier League shot export and match dimension. It is filtered to Manchester United team ID `32` and the nine target seasons from 2017/18 through 2025/26.

The reproducible output is written to `data/processed/fact_shots.parquet` (ignored by Git because it is a generated data artifact). Each row retains the provider match/event identifiers, source model, source URL, match context, player/assist fields, shot coordinates, xG, outcome flags, and derived canonical IDs.

Verified output:

- 4,900 Manchester United shots.
- Canonical shot IDs are unique.
- All rows retain source URLs.
- Parquet read-back returns all 4,900 rows.
- The test suite passes with 18 tests.

The OpenPlay loader reports four known event-coverage gaps and two provider data issues across the broad nine-season selection. None is a Manchester United match in the verified scope; the warnings remain visible during ingestion for auditability.
