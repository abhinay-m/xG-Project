# Presentation layer

`src/presentation.py` contains reusable Plotly builders for the goals-versus-xG
trend, exposure-adjusted game-state rates, shot map, and calibration curve.
The Streamlit dashboard in `app.py` composes these figures with filters and
uncertainty-aware tables.

Launch locally with:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

If generated files are absent, run `scripts\build_outputs.py` first.
