# Environment verification

Verified 29 November 2026 on Windows.

## Available

- Git 2.56.0.windows.4
- VS Code 1.120.0
- Bundled Python 3.12.14 (64-bit), used to create `.venv`
- NVIDIA GeForce RTX 5060, driver 592.19, CUDA 13.1
- Node.js and npm
- Project environment: `.venv`

## Installed and verified in `.venv`

- pandas 3.0.1
- numpy 2.3.5
- pyarrow 26.0.1
- duckdb 2.0.1
- scipy 1.18.1
- statsmodels 0.15.0
- plotly 7.2.0
- streamlit 1.67.0
- jupyterlab 4.6.6
- ipykernel 7.4.0
- pytest 9.2.0
- requests 2.34.2
- python-dotenv 1.2.4
- pydantic 2.14.3
- openplay 0.1.0, installed from the pinned Git commit in `requirements.txt`

`pip check` passes and the project smoke test passes.

## Warnings and limitations

- The normal `python`/`py` launchers are not on PATH; the project uses the bundled
  Python runtime to create the local environment.
- WinGet was not available, so no global Windows installation was attempted.
- Machine RAM and disk queries were restricted by the environment and were not
  inferred.
- Direct JupyterLab module import and kernel enumeration encountered a Windows
  Application Control policy blocking a native `rpds` DLL. The `jupyter lab
  --version` CLI check succeeds; this policy should be reviewed if JupyterLab
  cannot launch interactively on the host.
