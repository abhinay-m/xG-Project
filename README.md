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
data/raw/            Immutable downloaded source data (ignored by Git)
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

The OpenPlay package is intentionally not installed until its current package/API,
coverage, schema, licensing and reproducibility are checked in Phase 0.

## Data policy

Raw data, generated analytical files, credentials and machine-specific settings are
excluded from Git. Each imported dataset must have a provenance record covering its
source, URL/repository, version, download date, coverage, record count, licence and
extraction status.
