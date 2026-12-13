# Presentation layer

`src/presentation.py` contains reusable Plotly builders for the goals-versus-xG
trend, finishing residual, exposure-adjusted game-state rates and exposure,
time segmentation, pitch-based shot map, calibration, spatial zones, player
rankings, manager comparisons and Premier League benchmarks.

The Streamlit dashboard in `app.py` is organised into seven modules:

- Overview: headline KPIs, seasonal trends, shot-location profile and outcome mix.
- Finishing: manager-season residuals, shot quality versus conversion, manager-season calibration,
  location mix, shooter-position mix, player xG responsibility and player/zone residual drilldowns.
- Game state: full-team state exposure, exposure-adjusted rates and time bins.
- Shot profile: xG-scaled pitch map, zones and distance/angle summaries.
- Players: shooting, finishing and provider-supported direct chance creation.
- Managers & league: match-listed manager comparison and PL xG-per-match benchmark.
- Data explorer: auditable, filter-matched shot table and CSV export.

Global filters cover season, venue, opponent, match-listed manager, shooter,
pre-shot game state, outcome, time segment and penalty treatment. The dashboard
shows scope, provider/model and interpretation caveats alongside the affected
analysis.

Launch locally with:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

If generated files are absent, run `scripts\build_outputs.py` first.
