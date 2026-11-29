# Manchester United xG Analytics

Reproducible, local-first football analytics project based on the project PRD.

## Scope

- Manchester United, seasons 2017/18 through 2025/26.
- Shot-level xG, finishing, game state, shot location, player and manager analysis.
- Premier League as the primary competition and benchmark environment.
- Provider-specific xG values and provenance kept separate.

## Repository layout

```text
src/                 Python package and pipeline code
tests/               Unit and integration tests
notebooks/           Exploratory analysis notebooks
data/raw/openplay/   Immutable OpenPlay source release (CC-BY 4.0)
data/staging/        Normalised source tables (ignored by Git)
data/processed/      Canonical analytical tables (ignored by Git)
data/derived/        Aggregates and dashboard inputs (ignored by Git)
docs/                Feasibility reports and project documentation
```

## Setup

Create and activate the local environment, then install dependencies:

```powershell
<bundled-python> -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

OpenPlay is pinned to the verified source commit in `requirements.txt`. The first
ingestion feature is available through `src.openplay_ingest`; it validates provider
coverage and shot schemas before mapping data into the canonical project schema:

```powershell
.\.venv\Scripts\python.exe -m src.openplay_ingest --comp eng --season 2425 --rows 5
```

This command downloads only the selected provider tables into OpenPlay's local
cache. It does not download the full historical project dataset.

Rebuild all processed and analytical outputs from the tracked raw release:

```powershell
.\.venv\Scripts\python.exe scripts\build_outputs.py
```

## Data policy

The selected OpenPlay raw release is included under its CC-BY 4.0 terms. Attribution
and provenance are recorded in [DATA_LICENSE.md](DATA_LICENSE.md). Generated
analytical files, credentials and machine-specific settings remain excluded from
Git. Each imported dataset must have a provenance record covering its source,
URL/repository, version, download date, coverage, record count, licence and
extraction status.
