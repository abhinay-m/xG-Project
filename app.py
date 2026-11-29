"""Streamlit dashboard for the Manchester United xG project."""

from pathlib import Path

import pandas as pd
import streamlit as st

from src.presentation import calibration_curve, finishing_trend, game_state_rates, shot_map


ROOT = Path(__file__).parent
PROCESSED = ROOT / "data" / "processed"
DERIVED = ROOT / "data" / "derived"


@st.cache_data
def load_data() -> dict[str, pd.DataFrame]:
    files = {
        "shots": PROCESSED / "fact_shots_with_score_state.parquet",
        "location": DERIVED / "shot_location.parquet",
        "finishing": DERIVED / "finishing_by_season.parquet",
        "game_state": DERIVED / "game_state_by_season.parquet",
        "calibration": DERIVED / "xg_calibration.parquet",
        "players": DERIVED / "player_shooting.parquet",
    }
    missing = [str(path) for path in files.values() if not path.exists()]
    if missing:
        raise FileNotFoundError("Missing generated data files: " + ", ".join(missing))
    return {name: pd.read_parquet(path) for name, path in files.items()}


st.set_page_config(page_title="Manchester United xG Analytics", layout="wide")
st.title("Manchester United xG Analytics")
st.caption("OpenPlay data • 2017/18–2025/26 • CC-BY attribution in DATA_LICENSE.md")

try:
    data = load_data()
except FileNotFoundError as error:
    st.error(str(error))
    st.info("Run the project analysis-generation commands before launching the dashboard.")
    st.stop()

shots = data["shots"].merge(
    data["location"][["canonical_shot_id", "location_zone"]], on="canonical_shot_id", how="left", validate="one_to_one"
)
seasons = sorted(shots["season"].dropna().unique())
selected_seasons = st.sidebar.multiselect("Seasons", seasons, default=seasons)
states = ["drawing", "leading", "trailing"]
selected_states = st.sidebar.multiselect("Game state", states, default=states)
filtered = shots[shots["season"].isin(selected_seasons) & shots["game_state"].isin(selected_states)]

goals = int(filtered["is_goal"].sum())
xg = float(filtered["xg"].sum())
cols = st.columns(4)
cols[0].metric("Shots", f"{len(filtered):,}")
cols[1].metric("Goals", f"{goals:,}")
cols[2].metric("xG", f"{xg:.1f}")
cols[3].metric("Goals − xG", f"{goals - xg:+.1f}")

st.subheader("Season trend")
trend = data["finishing"][data["finishing"]["season"].isin(selected_seasons)]
st.plotly_chart(finishing_trend(trend), use_container_width=True)

left, right = st.columns(2)
with left:
    state = data["game_state"][data["game_state"]["season"].isin(selected_seasons)]
    state = state[state["game_state"].isin(selected_states)].groupby("game_state", as_index=False)[["shots_per_90", "xg_per_90", "goals_per_90"]].mean()
    st.plotly_chart(game_state_rates(state), use_container_width=True)
with right:
    calibration = data["calibration"]
    st.plotly_chart(calibration_curve(calibration), use_container_width=True)

st.subheader("Shot map")
st.plotly_chart(shot_map(filtered), use_container_width=True)

st.subheader("Player shooting")
players = data["players"][data["players"]["season"].isin(selected_seasons)]
st.dataframe(players.sort_values(["goals", "xg"], ascending=False), use_container_width=True, hide_index=True)

st.subheader("Filtered shot data")
st.dataframe(filtered[["season", "match_date", "player", "xg", "is_goal", "game_state", "location_zone"]], use_container_width=True, hide_index=True)
