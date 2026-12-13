"""Interactive Manchester United attacking-performance and xG dashboard."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.calibration import calibration_table, finishing_uncertainty
from src.presentation import (
    BLUE,
    GOLD,
    GRID,
    MUTED,
    NAVY,
    RED,
    STATE_COLORS,
    calibration_curve,
    finishing_residual,
    finishing_trend,
    game_state_rates,
    league_benchmark,
    manager_season_player_mix,
    manager_season_position_heatmap,
    manager_season_position_profile,
    manager_season_quality,
    manager_season_residual,
    manager_season_zone_heatmap,
    manager_scatter,
    player_contribution,
    residual_contributors,
    shot_map,
    state_exposure,
    time_profile,
    zone_profile,
)


ROOT = Path(__file__).parent
PROCESSED = ROOT / "data" / "processed"
DERIVED = ROOT / "data" / "derived"
TIME_SEGMENTS = ["0-15", "16-30", "31-45", "46-60", "61-75", "76-90", "90+"]
MIN_MANAGER_MATCHES = 5
POSITION_GROUPS = {
    "DL": "LB", "DML": "LB", "DR": "RB", "DMR": "RB",
    "AML": "LW", "ML": "LW", "AMR": "RW", "MR": "RW",
    "AMC": "AM", "MC": "CM", "DMC": "DM", "DC": "CB",
    "FW": "ST", "FWL": "ST", "FWR": "ST",
}


@st.cache_data
def load_data() -> dict[str, pd.DataFrame]:
    """Load versioned dashboard inputs once per file state."""

    files = {
        "shots": PROCESSED / "fact_shots_with_score_state.parquet",
        "location": DERIVED / "shot_location.parquet",
        "game_state": DERIVED / "game_state_by_season.parquet",
        "benchmark": DERIVED / "premier_league_team_benchmark.parquet",
    }
    missing = [str(path) for path in files.values() if not path.exists()]
    if missing:
        raise FileNotFoundError("Missing generated data files: " + ", ".join(missing))

    data = {name: pd.read_parquet(path) for name, path in files.items()}
    location_columns = ["canonical_shot_id", "location_zone", "location_area", "location_lane"]
    data["shots"] = data["shots"].merge(
        data["location"][location_columns], on="canonical_shot_id", how="left", validate="one_to_one"
    )
    # Do not retain the provider's broad categorical dictionary: its category
    # order contains unused historical labels and is not a temporal sort key.
    data["shots"]["season"] = data["shots"]["season"].astype(str)
    data["shots"]["time_segment"] = pd.cut(
        data["shots"]["minute"].fillna(0),
        bins=[-1, 15, 30, 45, 60, 75, 90, float("inf")],
        labels=TIME_SEGMENTS,
        ordered=True,
    )
    data["shots"]["position_group"] = (
        data["shots"]["preferred_position"].astype("string").map(POSITION_GROUPS).fillna("Unknown")
    )
    return data


def season_label(value: object) -> str:
    """Normalise OpenPlay integer season identifiers used by the league table."""

    text = str(value)
    if "/" in text:
        return text
    if text.isdigit() and len(text) == 4:
        return f"20{text[:2]}/{text[2:]}"
    return text


def season_summary(shots: pd.DataFrame) -> pd.DataFrame:
    """Calculate selected-population season metrics directly from shot records."""

    selected = shots.copy()
    selected["non_penalty_xg"] = selected["xg"].where(~selected["is_penalty"].fillna(False), 0)
    # The provider Parquet schema retains a broad categorical season dictionary.
    # Only observed seasons belong in the selected dashboard population; unused
    # categories can otherwise appear as empty labels on Plotly axes.
    summary = selected.groupby("season", as_index=False, observed=True).agg(
        matches=("canonical_match_id", "nunique"),
        shots=("canonical_shot_id", "size"),
        goals=("is_goal", "sum"),
        xg=("xg", "sum"),
        non_penalty_xg=("non_penalty_xg", "sum"),
    )
    summary["goals"] = summary["goals"].astype(int)
    summary["goals_minus_xg"] = summary["goals"] - summary["xg"]
    summary["xg_per_shot"] = summary["xg"] / summary["shots"]
    summary["conversion"] = summary["goals"] / summary["shots"]
    return summary.sort_values("season")


def player_summary(shots: pd.DataFrame) -> pd.DataFrame:
    selected = shots.dropna(subset=["player"]).copy()
    summary = selected.groupby("player", as_index=False).agg(
        shots=("canonical_shot_id", "size"), goals=("is_goal", "sum"), xg=("xg", "sum")
    )
    summary["goals"] = summary["goals"].astype(int)
    summary["goals_minus_xg"] = summary["goals"] - summary["xg"]
    summary["xg_per_shot"] = summary["xg"] / summary["shots"]
    summary["conversion"] = summary["goals"] / summary["shots"]
    return summary.sort_values(["xg", "goals"], ascending=False)


def creator_summary(shots: pd.DataFrame) -> pd.DataFrame:
    selected = shots.dropna(subset=["assisting_player"]).copy()
    summary = selected.groupby("assisting_player", as_index=False).agg(
        assisted_shots=("canonical_shot_id", "size"), assisted_goals=("is_goal", "sum"), xg_created=("xg", "sum")
    )
    summary["assisted_goals"] = summary["assisted_goals"].astype(int)
    summary["xg_per_assisted_shot"] = summary["xg_created"] / summary["assisted_shots"]
    return summary.sort_values("xg_created", ascending=False)


def manager_summary(shots: pd.DataFrame) -> pd.DataFrame:
    selected = shots.dropna(subset=["manager"]).copy()
    summary = selected.groupby(["season", "manager"], as_index=False).agg(
        matches=("canonical_match_id", "nunique"),
        shots=("canonical_shot_id", "size"), goals=("is_goal", "sum"), xg=("xg", "sum")
    )
    summary["goals"] = summary["goals"].astype(int)
    summary["goals_minus_xg"] = summary["goals"] - summary["xg"]
    summary["xg_per_match"] = summary["xg"] / summary["matches"]
    summary["goals_per_match"] = summary["goals"] / summary["matches"]
    return summary.sort_values(["season", "manager"])


def manager_season_summary(shots: pd.DataFrame) -> pd.DataFrame:
    """Build the finishing diagnostic grain: one row per manager-season."""

    summary = shots.groupby(["manager", "season"], as_index=False, observed=True).agg(
        matches=("canonical_match_id", "nunique"),
        shots=("canonical_shot_id", "size"),
        goals=("is_goal", "sum"),
        xg=("xg", "sum"),
        mean_distance_m=("distance_m", "mean"),
        mean_angle=("visible_angle", "mean"),
    )
    summary["goals"] = summary["goals"].astype(int)
    summary["goals_minus_xg"] = summary["goals"] - summary["xg"]
    summary["conversion"] = summary["goals"] / summary["shots"]
    summary["xg_per_shot"] = summary["xg"] / summary["shots"]
    return summary.sort_values(["season", "manager"]).reset_index(drop=True)


def manager_season_player_summary(shots: pd.DataFrame) -> pd.DataFrame:
    """Summarise player responsibility and residual inside each manager-season."""

    selected = shots.dropna(subset=["player"]).copy()
    table = selected.groupby(["manager", "season", "player"], as_index=False, observed=True).agg(
        shots=("canonical_shot_id", "size"), goals=("is_goal", "sum"), xg=("xg", "sum")
    )
    table["goals"] = table["goals"].astype(int)
    table["goals_minus_xg"] = table["goals"] - table["xg"]
    table["xg_per_shot"] = table["xg"] / table["shots"]
    table["xg_share"] = table["xg"] / table.groupby(["manager", "season"], observed=True)["xg"].transform("sum")
    table["shot_share"] = table["shots"] / table.groupby(["manager", "season"], observed=True)["shots"].transform("sum")
    return table


def manager_season_zone_summary(shots: pd.DataFrame) -> pd.DataFrame:
    """Summarise location mix and zone-level finishing by manager-season."""

    selected = shots.copy()
    selected["location_zone"] = selected["location_zone"].fillna("unknown")
    table = selected.groupby(["manager", "season", "location_zone"], as_index=False, observed=True).agg(
        shots=("canonical_shot_id", "size"), goals=("is_goal", "sum"), xg=("xg", "sum")
    )
    table["goals"] = table["goals"].astype(int)
    table["goals_minus_xg"] = table["goals"] - table["xg"]
    table["shot_share"] = table["shots"] / table.groupby(["manager", "season"], observed=True)["shots"].transform("sum")
    table["xg_per_shot"] = table["xg"] / table["shots"]
    return table


def manager_season_position_summary(shots: pd.DataFrame) -> pd.DataFrame:
    """Summarise shooter position, xG responsibility and outcome by manager-season."""

    table = shots.groupby(["manager", "season", "position_group"], as_index=False, observed=True).agg(
        shots=("canonical_shot_id", "size"), goals=("is_goal", "sum"), xg=("xg", "sum")
    )
    table["goals"] = table["goals"].astype(int)
    table["goals_minus_xg"] = table["goals"] - table["xg"]
    table["xg_per_shot"] = table["xg"] / table["shots"]
    table["xg_share"] = table["xg"] / table.groupby(["manager", "season"], observed=True)["xg"].transform("sum")
    table["shot_share"] = table["shots"] / table.groupby(["manager", "season"], observed=True)["shots"].transform("sum")
    return table


def state_summary(shots: pd.DataFrame, state_inputs: pd.DataFrame, seasons: list[str], states: list[str]) -> pd.DataFrame:
    """Combine filtered output with valid full-team exposure for selected seasons."""

    output = shots.groupby("game_state", as_index=False, observed=False).agg(
        shots=("canonical_shot_id", "size"), goals=("is_goal", "sum"), xg=("xg", "sum")
    )
    exposure = state_inputs[
        state_inputs["season"].isin(seasons) & state_inputs["game_state"].isin(states)
    ].groupby("game_state", as_index=False, observed=False).agg(
        exposure_minutes=("exposure_minutes", "sum"), exposure_seconds=("exposure_seconds", "sum")
    )
    result = pd.DataFrame({"game_state": states}).merge(exposure, on="game_state", how="left").merge(
        output, on="game_state", how="left"
    )
    for column in ("exposure_minutes", "exposure_seconds", "shots", "goals", "xg"):
        result[column] = result[column].fillna(0)
    result["goals"] = result["goals"].astype(int)
    denominator = result["exposure_seconds"].where(result["exposure_seconds"].ne(0)) / 5400
    result["shots_per_90"] = result["shots"] / denominator
    result["xg_per_90"] = result["xg"] / denominator
    result["goals_per_90"] = result["goals"] / denominator
    return result


def league_summary(benchmark: pd.DataFrame, seasons: list[str]) -> pd.DataFrame:
    selected = benchmark.copy()
    selected["season_label"] = selected["season"].map(season_label)
    selected = selected[selected["season_label"].isin(seasons)]
    summary = selected.groupby(["team_id", "team", "is_manchester_united"], as_index=False).agg(
        shots=("shots", "sum"), goals=("goals", "sum"), xg=("xg", "sum"), matches=("matches", "sum")
    )
    summary["goals_minus_xg"] = summary["goals"] - summary["xg"]
    summary["xg_per_match"] = summary["xg"] / summary["matches"]
    summary["goals_per_match"] = summary["goals"] / summary["matches"]
    summary["xg_rank"] = summary["xg_per_match"].rank(method="min", ascending=False).astype(int)
    return summary


st.set_page_config(page_title="Manchester United xG Analytics", page_icon="MU", layout="wide", initial_sidebar_state="expanded")
st.markdown(
    """
    <style>
        .block-container {max-width: 1500px; padding-top: 1.2rem; padding-bottom: 2.8rem;}
        [data-testid="stSidebar"] {background: #101828;}
        [data-testid="stSidebar"] * {color: #F9FAFB;}
        [data-testid="stSidebar"] [data-baseweb="select"],
        [data-testid="stSidebar"] [data-baseweb="select"] > div,
        [data-testid="stSidebar"] [data-baseweb="select"] > div > div,
        [data-testid="stSidebar"] [data-baseweb="select"] [role="button"] {
            background-color: #F8FAFC !important;
            color: #101828 !important;
            opacity: 1 !important;
        }
        [data-testid="stSidebar"] [data-baseweb="select"] span,
        [data-testid="stSidebar"] [data-baseweb="select"] input,
        [data-testid="stSidebar"] [data-baseweb="select"] [role="button"] * {
            color: #101828 !important;
            -webkit-text-fill-color: #101828 !important;
            opacity: 1 !important;
        }
        [data-testid="stSidebar"] .stCaption {color: #D0D5DD !important;}
        .hero {background: linear-gradient(118deg, #101828 0%, #202f4a 66%, #DA291C 160%); border-radius: 18px;
               padding: 28px 32px 26px; color: white; margin-bottom: 18px;}
        .hero-kicker {font-size: 0.75rem; letter-spacing: 0.16em; text-transform: uppercase; color: #D6A84B; font-weight: 700;}
        .hero h1 {font-size: 2.2rem; margin: 0.25rem 0 0.35rem; line-height: 1.05; color: white;}
        .hero p {margin: 0; color: #E5E7EB; font-size: 1rem;}
        [data-testid="stMetric"] {background: #FFFFFF; border: 1px solid #E8ECF2; border-radius: 12px; padding: 12px 14px;}
        [data-testid="stMetricLabel"] {color: #667085; font-size: 0.8rem;}
        [data-testid="stMetricValue"] {color: #101828;}
        .module-note {background: #F8FAFC; border-left: 3px solid #DA291C; border-radius: 4px; padding: 9px 12px; color: #475467; font-size: 0.88rem;}
        .filter-summary {color: #475467; font-size: 0.9rem; margin: 0.2rem 0 1rem;}
        .small-card {border: 1px solid #E8ECF2; border-radius: 12px; padding: 14px 16px; background: #FFFFFF;}
    </style>
    """,
    unsafe_allow_html=True,
)

try:
    data = load_data()
except FileNotFoundError as error:
    st.error(str(error))
    st.info("Run ` .\\.venv\\Scripts\\python.exe scripts\\build_outputs.py ` from the repository root, then restart the dashboard.")
    st.stop()

# Apply the minimum manager-season tenure rule before deriving any dashboard metric.
# Tenure is measured as distinct United matches for that provider-listed manager
# within that football season. A manager's longer spell in another season does
# not make a short caretaker/interim spell eligible.
all_shots = data["shots"].copy()
manager_season_match_counts = (
    all_shots.dropna(subset=["manager"])
    .groupby(["manager", "season"])["canonical_match_id"]
    .nunique()
)
eligible_manager_seasons = manager_season_match_counts[
    manager_season_match_counts.ge(MIN_MANAGER_MATCHES)
].reset_index()[["manager", "season"]]
shots = all_shots.merge(
    eligible_manager_seasons,
    on=["manager", "season"],
    how="inner",
    validate="many_to_one",
)
excluded_short_tenure_shots = len(all_shots) - len(shots)
seasons = sorted(shots["season"].dropna().unique())
states = ["drawing", "leading", "trailing"]
outcomes = sorted(shots["outcome"].dropna().unique())
home_away_options = sorted(shots["home_away"].dropna().unique())
opponents = sorted(shots["opponent"].dropna().unique())
managers = sorted(shots["manager"].dropna().unique())
players = sorted(shots["player"].dropna().unique())

with st.sidebar:
    st.markdown("## Analysis controls")
    st.caption("Global filters apply to every module and exported shot record.")
    selected_seasons = st.multiselect("Seasons", seasons, default=seasons)
    selected_home_away = st.multiselect("Venue", home_away_options, default=home_away_options)
    selected_opponents = st.multiselect("Opponent", opponents, placeholder="All opponents")
    selected_managers = st.multiselect("Match-listed manager", managers, placeholder="All managers")
    selected_players = st.multiselect("Shooter", players, placeholder="All shooters")
    selected_states = st.multiselect("Game state before shot", states, default=states)
    selected_outcomes = st.multiselect("Shot outcome", outcomes, default=outcomes)
    selected_time = st.multiselect("Match-time segment", TIME_SEGMENTS, default=TIME_SEGMENTS)
    penalty_mode = st.selectbox("Penalty treatment", ["Non-penalty only", "All shots", "Penalties only"], index=0)
    st.divider()
    st.markdown("**Dataset scope**")
    st.caption("OpenPlay xG v1 | Premier League | 2017/18-2025/26 | 342 tracked United matches")
    st.caption(f"All charts exclude manager tenures shorter than {MIN_MANAGER_MATCHES} matches ({excluded_short_tenure_shots:,} shots excluded).")
    st.caption("Manager labels come from the provider's match metadata. They are not independently verified spell records.")

filtered = shots[
    shots["season"].isin(selected_seasons)
    & shots["home_away"].isin(selected_home_away)
    & shots["game_state"].isin(selected_states)
    & shots["outcome"].isin(selected_outcomes)
    & shots["time_segment"].isin(selected_time)
].copy()
if selected_opponents:
    filtered = filtered[filtered["opponent"].isin(selected_opponents)]
if selected_managers:
    filtered = filtered[filtered["manager"].isin(selected_managers)]
if selected_players:
    filtered = filtered[filtered["player"].isin(selected_players)]
if penalty_mode == "Non-penalty only":
    filtered = filtered[~filtered["is_penalty"].fillna(False)]
elif penalty_mode == "Penalties only":
    filtered = filtered[filtered["is_penalty"].fillna(False)]

st.markdown(
    """
    <div class="hero">
      <div class="hero-kicker">Manchester United attacking intelligence</div>
      <h1>Expected goals, made explorable.</h1>
      <p>Trace how much United create, where it comes from, who drives it, and how outcomes compare with model expectation.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

filter_text = f"{len(selected_seasons)} season(s) | {len(filtered):,} shots in the current selection | {filtered['canonical_match_id'].nunique():,} matches"
st.markdown(f"<div class='filter-summary'>{filter_text}</div>", unsafe_allow_html=True)

if filtered.empty:
    st.warning("No shots match the current filter combination. Expand one or more filters in the sidebar.")
    st.stop()

valid_xg = filtered["xg"].notna()
total_xg = filtered.loc[valid_xg, "xg"].sum()
total_goals = int(filtered["is_goal"].sum())
total_shots = len(filtered)
non_penalty_xg = filtered.loc[~filtered["is_penalty"].fillna(False), "xg"].sum()
matches = filtered["canonical_match_id"].nunique()
xg_per_shot = total_xg / valid_xg.sum() if valid_xg.any() else float("nan")

kpis = st.columns(6)
kpis[0].metric("Matches", f"{matches:,}")
kpis[1].metric("Shots", f"{total_shots:,}")
kpis[2].metric("xG", f"{total_xg:.1f}")
kpis[3].metric("Goals", f"{total_goals:,}")
kpis[4].metric("Goals - xG", f"{total_goals - total_xg:+.1f}")
kpis[5].metric("Non-penalty xG", f"{non_penalty_xg:.1f}")

summary = season_summary(filtered)
manager_season_table = manager_season_summary(filtered)
manager_season_players = manager_season_player_summary(filtered)
manager_season_zones = manager_season_zone_summary(filtered)
manager_season_positions = manager_season_position_summary(filtered)
top_three_xg = (
    manager_season_players.sort_values("xg", ascending=False)
    .groupby(["manager", "season"], observed=True)
    .head(3)
    .groupby(["manager", "season"], as_index=False, observed=True)["xg_share"]
    .sum()
    .rename(columns={"xg_share": "top_three_xg_share"})
)
top_player = (
    manager_season_players.sort_values("xg", ascending=False)
    .drop_duplicates(["manager", "season"])
    [["manager", "season", "player", "xg_share"]]
    .rename(columns={"player": "top_xg_player", "xg_share": "top_xg_share"})
)
manager_season_table = manager_season_table.merge(top_three_xg, on=["manager", "season"], how="left")
manager_season_table = manager_season_table.merge(top_player, on=["manager", "season"], how="left")
state_table = state_summary(filtered, data["game_state"], selected_seasons, selected_states)
players_table = player_summary(filtered)
creators_table = creator_summary(filtered)
managers_table = manager_summary(filtered)
zone_table = filtered.groupby("location_zone", as_index=False, dropna=False, observed=False).agg(
    shots=("canonical_shot_id", "size"), goals=("is_goal", "sum"), xg=("xg", "sum")
)
zone_table["location_zone"] = zone_table["location_zone"].fillna("Unknown").str.replace("_", " ").str.title()
time_table = filtered.groupby("time_segment", as_index=False, observed=False).agg(
    shots=("canonical_shot_id", "size"), goals=("is_goal", "sum"), xg=("xg", "sum")
)
time_table["time_segment"] = pd.Categorical(time_table["time_segment"], categories=TIME_SEGMENTS, ordered=True)
time_table = time_table.sort_values("time_segment")

tab_overview, tab_finishing, tab_state, tab_spatial, tab_players, tab_context, tab_data = st.tabs(
    ["Overview", "Finishing", "Game state", "Shot profile", "Players", "Managers & league", "Data explorer"]
)

with tab_overview:
    left, right = st.columns((1.35, 1))
    with left:
        st.plotly_chart(finishing_trend(summary), width="stretch", key="overview_trend")
    with right:
        st.plotly_chart(finishing_residual(summary), width="stretch", key="overview_residual")
    left, right = st.columns(2)
    with left:
        st.plotly_chart(zone_profile(zone_table), width="stretch", key="overview_zones")
    with right:
        outcome_table = filtered.groupby("outcome", as_index=False).agg(shots=("canonical_shot_id", "size"))
        outcome_table = outcome_table.sort_values("shots", ascending=True)
        outcome_fig = go.Figure(
            go.Bar(
                y=outcome_table["outcome"], x=outcome_table["shots"], orientation="h",
                marker_color=[GOLD if item == "Goal" else "#98A2B3" for item in outcome_table["outcome"]],
                hovertemplate="%{y}<br>Shots: %{x:,.0f}<extra></extra>",
            )
        )
        outcome_fig.update_layout(
            title={"text": "Outcome mix", "font": {"size": 17, "color": NAVY}}, template="plotly_white", height=360,
            margin={"l": 18, "r": 18, "t": 58, "b": 20}, paper_bgcolor="white", plot_bgcolor="white",
            font={"family": "Inter, Segoe UI, Arial, sans-serif", "color": NAVY},
        )
        outcome_fig.update_xaxes(title="Shots", showgrid=False, linecolor=GRID)
        outcome_fig.update_yaxes(showgrid=True, gridcolor=GRID)
        st.plotly_chart(outcome_fig, width="stretch", key="overview_outcomes")
    st.markdown(
        f"<div class='module-note'>Coverage: {matches:,} matches and {total_shots:,} shots in the current view. "
        f"xG is available for {valid_xg.sum():,}/{total_shots:,} shots ({valid_xg.mean():.1%}). "
        "The dashboard uses the provider's OpenPlay xG model; it should not be mixed with another provider's xG.</div>",
        unsafe_allow_html=True,
    )

with tab_finishing:
    st.markdown(
        "<div class='module-note'>This module uses manager-season as the unit of analysis. "
        "A season with multiple managers is split into separate spells, and every displayed spell has at least five matches. "
        "The provider does not supply reliable player-position labels, so player identity and shot-location proxies are used instead of inferring roles.</div>",
        unsafe_allow_html=True,
    )
    st.plotly_chart(manager_season_residual(manager_season_table), width="stretch", key="finishing_manager_season_residual")

    left, right = st.columns((1.1, 1))
    with left:
        st.plotly_chart(manager_season_quality(manager_season_table), width="stretch", key="finishing_manager_season_quality")
    with right:
        calibration = manager_season_table.rename(
            columns={"xg_per_shot": "expected_rate", "conversion": "observed_rate"}
        )[["manager", "season", "expected_rate", "observed_rate", "shots", "goals"]].copy()
        calibration["manager_season"] = calibration["manager"].astype(str) + " | " + calibration["season"].astype(str)
        uncertainty = finishing_uncertainty(
            filtered.assign(season=filtered["season"].astype(str)), group_by=("manager", "season")
        )
        calibration = calibration.merge(uncertainty[["manager", "season", "ci_low", "ci_high"]], on=["manager", "season"], how="left")
        st.plotly_chart(
            calibration_curve(calibration, title="Manager-season calibration: xG/shot versus conversion"),
            width="stretch", key="finishing_manager_season_calibration",
        )
        st.caption("Each point is one manager-season. The axes are zoomed to the observed range; error bars are 95% Wilson intervals for conversion.")

    st.subheader("Where the residual changed")
    left, right = st.columns(2)
    with left:
        st.plotly_chart(manager_season_zone_heatmap(manager_season_zones), width="stretch", key="finishing_manager_season_zones")
    with right:
        st.plotly_chart(manager_season_position_heatmap(manager_season_positions), width="stretch", key="finishing_manager_season_positions")

    display_manager_season = manager_season_table.copy()
    display_manager_season["manager-season"] = display_manager_season["manager"].astype(str) + " | " + display_manager_season["season"].astype(str)
    st.dataframe(
        display_manager_season[["manager-season", "matches", "shots", "xg", "goals", "goals_minus_xg", "xg_per_shot", "conversion", "mean_distance_m", "top_xg_player", "top_xg_share", "top_three_xg_share"]],
        column_config={
            "xg": st.column_config.NumberColumn("xG", format="%.1f"),
            "goals_minus_xg": st.column_config.NumberColumn("Goals - xG", format="%+.1f"),
            "xg_per_shot": st.column_config.NumberColumn("xG / shot", format="%.3f"),
            "conversion": st.column_config.NumberColumn("Conversion", format="%.1f%%"),
            "mean_distance_m": st.column_config.NumberColumn("Mean distance (m)", format="%.1f"),
            "top_xg_share": st.column_config.NumberColumn("Top player xG share", format="%.1f%%"),
            "top_three_xg_share": st.column_config.NumberColumn("Top 3 xG share", format="%.1f%%"),
        },
        width="stretch",
        hide_index=True,
    )

    focus_options = display_manager_season["manager-season"].tolist()
    focus_key = st.selectbox("Inspect one manager-season", focus_options, key="finishing_focus_manager_season")
    focus_row = display_manager_season[display_manager_season["manager-season"].eq(focus_key)].iloc[0]
    focus_manager = focus_row["manager"]
    focus_season = focus_row["season"]
    focus_players = manager_season_players[
        manager_season_players["manager"].eq(focus_manager) & manager_season_players["season"].eq(focus_season)
    ].copy()
    focus_zones = manager_season_zones[
        manager_season_zones["manager"].eq(focus_manager) & manager_season_zones["season"].eq(focus_season)
    ].copy()
    focus_positions = manager_season_positions[
        manager_season_positions["manager"].eq(focus_manager) & manager_season_positions["season"].eq(focus_season)
    ].copy()
    player_contributors = focus_players.assign(abs_residual=lambda frame: frame["goals_minus_xg"].abs()).nlargest(10, "abs_residual")
    zone_contributors = focus_zones.assign(abs_residual=lambda frame: frame["goals_minus_xg"].abs()).nlargest(10, "abs_residual")
    st.subheader(f"Driver drilldown: {focus_key}")
    left, right = st.columns(2)
    with left:
        st.plotly_chart(manager_season_player_mix(focus_players), width="stretch", key="finishing_focus_player_mix")
    with right:
        st.plotly_chart(
            residual_contributors(player_contributors, label_column="player", title="Player residual contributions"),
            width="stretch", key="finishing_focus_player_residual",
        )
    left, right = st.columns(2)
    with left:
        st.plotly_chart(manager_season_position_profile(focus_positions), width="stretch", key="finishing_focus_position_profile")
    with right:
        st.dataframe(
            focus_positions[["position_group", "shots", "xg", "goals", "goals_minus_xg", "xg_per_shot", "xg_share", "shot_share"]],
            column_config={
                "xg": st.column_config.NumberColumn("xG", format="%.1f"),
                "goals_minus_xg": st.column_config.NumberColumn("Goals - xG", format="%+.1f"),
                "xg_per_shot": st.column_config.NumberColumn("xG / shot", format="%.3f"),
                "xg_share": st.column_config.NumberColumn("xG share", format="%.1f%%"),
                "shot_share": st.column_config.NumberColumn("Shot share", format="%.1f%%"),
            },
            width="stretch", hide_index=True,
        )
    st.plotly_chart(
        residual_contributors(zone_contributors, label_column="location_zone", title="Location-zone residual contributions"),
        width="stretch", key="finishing_focus_zone_residual",
    )
    st.info(
        "Interpretation: xG per shot describes the quality of the chances; conversion and goals minus xG describe execution against those chances; "
        "player xG share and zone mix describe responsibility and shot-selection shifts. These data cannot identify a player's tactical position."
    )

with tab_state:
    st.markdown("<div class='module-note'>Rates divide selected shot output by United's full-team minutes in each score state for the selected seasons. If you filter to a player, opponent, or outcome, interpret the rate as output within team state exposure, not a standalone match rate.</div>", unsafe_allow_html=True)
    left, right = st.columns(2)
    with left:
        st.plotly_chart(game_state_rates(state_table), width="stretch", key="state_rates")
    with right:
        st.plotly_chart(state_exposure(state_table), width="stretch", key="state_exposure")
    left, right = st.columns((1.25, 1))
    with left:
        st.plotly_chart(time_profile(time_table), width="stretch", key="state_time")
    with right:
        display_state = state_table[["game_state", "exposure_minutes", "shots", "xg", "goals", "shots_per_90", "xg_per_90", "goals_per_90"]].copy()
        st.subheader("State ledger")
        st.dataframe(
            display_state,
            column_config={
                "exposure_minutes": st.column_config.NumberColumn("Minutes", format="%.0f"),
                "xg": st.column_config.NumberColumn("xG", format="%.1f"),
                "shots_per_90": st.column_config.NumberColumn("Shots / 90", format="%.2f"),
                "xg_per_90": st.column_config.NumberColumn("xG / 90", format="%.2f"),
                "goals_per_90": st.column_config.NumberColumn("Goals / 90", format="%.2f"),
            },
            hide_index=True,
            width="stretch",
        )

with tab_spatial:
    st.markdown("<div class='module-note'>Coordinates are provider-normalised to the attacking direction. Gold markers are goals; larger markers carry more xG.</div>", unsafe_allow_html=True)
    st.plotly_chart(shot_map(filtered), width="stretch", key="spatial_shot_map")
    left, right = st.columns(2)
    with left:
        st.plotly_chart(zone_profile(zone_table), width="stretch", key="spatial_zones")
    with right:
        distance_table = filtered.groupby("game_state", as_index=False, observed=False).agg(
            shots=("canonical_shot_id", "size"), mean_distance_m=("distance_m", "mean"), mean_angle=("visible_angle", "mean"), xg=("xg", "sum")
        )
        distance_fig = go.Figure(
            go.Bar(
                x=distance_table["game_state"], y=distance_table["mean_distance_m"],
                marker_color=[STATE_COLORS.get(value, MUTED) for value in distance_table["game_state"]],
                customdata=distance_table[["shots", "mean_angle", "xg"]].to_numpy(),
                hovertemplate="%{x}<br>Mean distance: %{y:.1f} m<br>Shots: %{customdata[0]:.0f}<br>Mean angle: %{customdata[1]:.2f} rad<br>xG: %{customdata[2]:.1f}<extra></extra>",
            )
        )
        distance_fig.update_layout(
            title={"text": "Shot geometry by game state", "font": {"size": 17, "color": NAVY}}, template="plotly_white", height=360,
            margin={"l": 18, "r": 18, "t": 58, "b": 20}, paper_bgcolor="white", plot_bgcolor="white",
            font={"family": "Inter, Segoe UI, Arial, sans-serif", "color": NAVY},
        )
        distance_fig.update_yaxes(title="Mean distance (m)", gridcolor=GRID)
        distance_fig.update_xaxes(showgrid=False)
        st.plotly_chart(distance_fig, width="stretch", key="spatial_geometry")
    st.subheader("Location ledger")
    location_display = zone_table.sort_values("xg", ascending=False).copy()
    location_display["conversion"] = location_display["goals"] / location_display["shots"]
    st.dataframe(
        location_display,
        column_config={"xg": st.column_config.NumberColumn("xG", format="%.1f"), "conversion": st.column_config.NumberColumn("Conversion", format="%.1f%%")},
        hide_index=True,
        width="stretch",
    )

with tab_players:
    st.markdown("<div class='module-note'>Creator output means direct assisted-shot xG only. It does not infer key passes or broader shot creation where the provider does not explicitly support it.</div>", unsafe_allow_html=True)
    minimum_shots = st.slider("Minimum shots for player tables", min_value=1, max_value=100, value=10, step=1)
    qualified_players = players_table[players_table["shots"].ge(minimum_shots)].copy()
    left, right = st.columns(2)
    with left:
        st.plotly_chart(player_contribution(qualified_players, metric="xg", title="Top shooters by xG", label="xG"), width="stretch", key="player_shooting")
    with right:
        st.plotly_chart(player_contribution(creators_table, metric="xg_created", title="Top direct creators by xG created", label="xG created"), width="stretch", key="player_creators")
    st.subheader("Shooting and finishing")
    st.dataframe(
        qualified_players,
        column_config={
            "xg": st.column_config.NumberColumn("xG", format="%.1f"),
            "goals_minus_xg": st.column_config.NumberColumn("Goals - xG", format="%+.1f"),
            "xg_per_shot": st.column_config.NumberColumn("xG / shot", format="%.3f"),
            "conversion": st.column_config.NumberColumn("Conversion", format="%.1f%%"),
        },
        hide_index=True,
        width="stretch",
    )
    with st.expander("Direct chance creation table", expanded=False):
        st.dataframe(
            creators_table,
            column_config={
                "xg_created": st.column_config.NumberColumn("xG created", format="%.1f"),
                "xg_per_assisted_shot": st.column_config.NumberColumn("xG / assisted shot", format="%.3f"),
            },
            hide_index=True,
            width="stretch",
        )

with tab_context:
    st.markdown("<div class='module-note'>Manager comparisons are descriptive. Opposition, squad quality, injuries, recruitment, venue, and transition periods all confound apparent differences.</div>", unsafe_allow_html=True)
    left, right = st.columns((1.18, 1))
    with left:
        if managers_table.empty:
            st.info("No manager-labelled shots match the current filters.")
        else:
            st.plotly_chart(manager_scatter(managers_table), width="stretch", key="context_managers")
    with right:
        st.subheader("Manager-season ledger")
        st.dataframe(
            managers_table,
            column_config={
                "xg": st.column_config.NumberColumn("xG", format="%.1f"),
                "goals_minus_xg": st.column_config.NumberColumn("Goals - xG", format="%+.1f"),
                "xg_per_match": st.column_config.NumberColumn("xG / match", format="%.2f"),
                "goals_per_match": st.column_config.NumberColumn("Goals / match", format="%.2f"),
            },
            hide_index=True,
            width="stretch",
        )
    benchmark = league_summary(data["benchmark"], selected_seasons)
    peer_options = sorted(benchmark.loc[~benchmark["is_manchester_united"], "team"].unique())
    default_peers = [team for team in ["Arsenal", "Liverpool", "Man City", "Chelsea", "Tottenham"] if team in peer_options]
    selected_peers = st.multiselect("Highlight league peers", peer_options, default=default_peers, key="league_peers")
    st.plotly_chart(league_benchmark(benchmark, selected_peers), width="stretch", key="context_league")
    united_rank = benchmark.loc[benchmark["is_manchester_united"]]
    if not united_rank.empty:
        rank = int(united_rank["xg_rank"].iloc[0])
        st.caption(f"United rank {rank} of {len(benchmark)} teams by xG per match across the selected season set. League benchmark uses the provider's full Premier League data and is not affected by shot-level player/opponent filters.")

with tab_data:
    st.markdown("<div class='module-note'>Every visible aggregate above comes from this filtered shot population. Export it for audit, notebook work, or a presentation handoff.</div>", unsafe_allow_html=True)
    export_columns = [
        "canonical_shot_id", "match_date", "season", "competition", "opponent", "home_away", "manager", "player", "assisting_player",
        "minute", "time_segment", "game_state", "location_zone", "distance_m", "visible_angle", "xg", "is_goal", "is_penalty", "outcome", "source_url",
    ]
    export = filtered[export_columns].sort_values(["match_date", "minute", "canonical_shot_id"]).copy()
    st.download_button(
        "Download filtered shots as CSV",
        data=export.to_csv(index=False).encode("utf-8"),
        file_name="manchester_united_xg_filtered_shots.csv",
        mime="text/csv",
    )
    st.dataframe(
        export,
        column_config={
            "xg": st.column_config.NumberColumn("xG", format="%.3f"),
            "distance_m": st.column_config.NumberColumn("Distance (m)", format="%.1f"),
            "visible_angle": st.column_config.NumberColumn("Angle (rad)", format="%.2f"),
            "source_url": st.column_config.LinkColumn("Provider match link", display_text="Open match"),
        },
        hide_index=True,
        width="stretch",
        height=560,
    )
    st.caption("Source: OpenPlay (Noah Bair), CC-BY 4.0. See DATA_LICENSE.md for attribution, provenance, and redistribution notes.")
