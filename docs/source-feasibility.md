# Source feasibility

Status: initial feasibility complete; historical data download is still pending.

## OpenPlay initial findings

- Official Python package installed from `nlbair/openplay-py` at commit
  `1cd14ec8d9bdcdec5152ab361d2b520ba6c68008`.
- Package version: `0.1.0` preview.
- Official snapshot documentation reports Premier League coverage from 2014/15
  through 2025/26 with explicit coverage, known-gaps and data-issues files.
- The release includes shots, events, matches, lineups, player/team statistics,
  players, teams and competitions; each shot has provider xG.
- Coordinates are documented on a 0-100 scale, with teams attacking toward
  `x = 100`; expanded minutes include stoppage time.
- Data is a snapshot and must be downloaded only after validating the specific
  competition-season files needed for this project.
- Data attribution and licensing must be retained in provenance metadata. The
  project now redistributes the selected OpenPlay release files under CC-BY 4.0
  with attribution in `DATA_LICENSE.md`.

Understat/xG Tables and StatsBomb Open Data remain secondary-source candidates.
They will be evaluated separately and their xG values will not be combined with
OpenPlay values without an explicit methodology.
