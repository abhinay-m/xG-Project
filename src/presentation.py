"""Plotly presentation builders for the Manchester United xG dashboard."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go


NAVY = "#101828"
MUTED = "#667085"
RED = "#DA291C"
GOLD = "#D6A84B"
BLUE = "#2459A6"
TEAL = "#159A9C"
GRID = "#E8ECF2"
STATE_COLORS = {"leading": "#159A9C", "drawing": "#667085", "trailing": "#DA291C"}


def _base_layout(fig: go.Figure, title: str, *, height: int = 360) -> go.Figure:
    """Apply a restrained, consistent visual system to dashboard figures."""

    fig.update_layout(
        title={"text": title, "font": {"size": 17, "color": NAVY}},
        template="plotly_white",
        height=height,
        margin={"l": 18, "r": 18, "t": 58, "b": 20},
        paper_bgcolor="white",
        plot_bgcolor="white",
        font={"family": "Inter, Segoe UI, Arial, sans-serif", "color": NAVY},
        legend={"orientation": "h", "y": 1.12, "x": 0, "font": {"size": 11}},
        hoverlabel={"bgcolor": NAVY, "font": {"color": "white"}},
    )
    fig.update_xaxes(showgrid=False, zeroline=False, linecolor=GRID)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, linecolor=GRID)
    return fig


def finishing_trend(table: pd.DataFrame) -> go.Figure:
    """Goals and xG trend, retaining a compact two-series comparison."""

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=table["season"], y=table["xg"], name="xG", mode="lines+markers",
            line={"color": BLUE, "width": 3}, marker={"size": 7},
            hovertemplate="%{x}<br>xG: %{y:.1f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=table["season"], y=table["goals"], name="Goals", mode="lines+markers",
            line={"color": RED, "width": 3}, marker={"size": 7},
            hovertemplate="%{x}<br>Goals: %{y:.0f}<extra></extra>",
        )
    )
    _base_layout(fig, "Goals versus xG by season")
    fig.update_yaxes(title="Goals / xG")
    return fig


def finishing_residual(table: pd.DataFrame) -> go.Figure:
    """Goals minus xG by season with an explicit neutral reference line."""

    values = table["goals_minus_xg"]
    fig = go.Figure(
        go.Bar(
            x=table["season"], y=values,
            marker_color=[TEAL if value >= 0 else RED for value in values],
            customdata=table[["goals", "xg"]].to_numpy(),
            hovertemplate="%{x}<br>Goals - xG: %{y:+.1f}<br>Goals: %{customdata[0]:.0f}<br>xG: %{customdata[1]:.1f}<extra></extra>",
        )
    )
    _base_layout(fig, "Finishing residual by season")
    fig.add_hline(y=0, line_color=MUTED, line_width=1)
    fig.update_yaxes(title="Goals - xG")
    return fig


def manager_season_residual(table: pd.DataFrame) -> go.Figure:
    """Chronological finishing residual for each eligible manager-season."""

    selected = table.copy()
    selected["manager_season"] = selected["manager"].astype(str) + " | " + selected["season"].astype(str)
    selected = selected.sort_values(["season", "manager", "goals_minus_xg"])
    fig = go.Figure(
        go.Bar(
            x=selected["goals_minus_xg"], y=selected["manager_season"], orientation="h",
            marker_color=[TEAL if value >= 0 else RED for value in selected["goals_minus_xg"]],
            customdata=selected[["matches", "shots", "goals", "xg", "goals_xg_ratio_minus_one"]].to_numpy(),
            hovertemplate=(
                "%{y}<br>Goals - xG: %{x:+.1f}<br>Goals: %{customdata[2]:.0f}"
                "<br>xG: %{customdata[3]:.1f}<br>Goals / xG - 1: %{customdata[4]:+.1%}"
                "<br>Shots: %{customdata[1]:.0f}"
                "<br>Matches: %{customdata[0]:.0f}<extra></extra>"
            ),
        )
    )
    _base_layout(fig, "Finishing residual by manager-season (5+ matches)", height=max(420, len(selected) * 31))
    fig.add_vline(x=0, line_color=MUTED, line_width=1)
    fig.update_xaxes(title="Goals - xG")
    fig.update_yaxes(title=None, categoryorder="array", categoryarray=selected["manager_season"].tolist())
    return fig


def manager_season_quality(table: pd.DataFrame) -> go.Figure:
    """Compare shot quality and conversion for each manager-season."""

    selected = table.copy()
    selected["manager_season"] = selected["manager"].astype(str) + " | " + selected["season"].astype(str)
    fig = go.Figure(
        go.Scatter(
            x=selected["xg_per_shot"], y=selected["conversion"], mode="markers+text",
            text=selected["manager_season"], textposition="top center", textfont={"size": 9},
            marker={
                "size": 8 + selected["shots"].clip(lower=1) ** 0.5,
                "color": selected["goals_minus_xg"],
                "colorscale": [[0, RED], [0.5, "#D0D5DD"], [1, TEAL]],
                "showscale": True, "colorbar": {"title": "Goals - xG"},
                "line": {"color": "white", "width": 1},
            },
            customdata=selected[["matches", "shots", "xg", "goals_minus_xg"]].to_numpy(),
            hovertemplate=(
                "%{text}<br>xG / shot: %{x:.3f}<br>Conversion: %{y:.1%}"
                "<br>Shots: %{customdata[1]:.0f}<br>xG: %{customdata[2]:.1f}"
                "<br>Goals - xG: %{customdata[3]:+.1f}<extra></extra>"
            ),
        )
    )
    _base_layout(fig, "Shot quality versus conversion by manager-season", height=500)
    fig.update_xaxes(title="xG per shot")
    fig.update_yaxes(title="Observed conversion", tickformat=".0%")
    return fig


def manager_season_zone_heatmap(table: pd.DataFrame) -> go.Figure:
    """Heatmap of shot share by location zone and manager-season."""

    selected = table.copy()
    selected["_season_start"] = pd.to_numeric(selected["season"].astype(str).str[:4], errors="coerce")
    selected = selected.sort_values(["_season_start", "manager", "location_zone"])
    selected["manager_season"] = selected["manager"].astype(str) + " | " + selected["season"].astype(str)
    pivot = selected.pivot_table(index="manager_season", columns="location_zone", values="shot_share", aggfunc="sum", fill_value=0)
    pivot = pivot.loc[selected.drop_duplicates("manager_season")["manager_season"].tolist()]
    pivot = pivot.reindex(sorted(pivot.columns), axis=1)
    fig = go.Figure(
        go.Heatmap(
            z=pivot.to_numpy() * 100, x=[str(value).replace("_", " ") for value in pivot.columns], y=pivot.index,
            colorscale=[[0, "#F8FAFC"], [0.45, "#B9D4F5"], [1, BLUE]],
            colorbar={"title": "Shot share %"},
            hovertemplate="%{y}<br>%{x}<br>Shot share: %{z:.1f}%<extra></extra>",
        )
    )
    _base_layout(fig, "Where shots came from by manager-season", height=max(430, len(pivot) * 30))
    fig.update_xaxes(title=None, tickangle=-35)
    fig.update_yaxes(title=None, autorange="reversed")
    return fig


def manager_season_position_heatmap(table: pd.DataFrame) -> go.Figure:
    """Heatmap of shooter-position xG share by manager-season."""

    selected = table.copy()
    selected["_season_start"] = pd.to_numeric(selected["season"].astype(str).str[:4], errors="coerce")
    selected = selected.sort_values(["_season_start", "manager", "position_group"])
    selected["manager_season"] = selected["manager"].astype(str) + " | " + selected["season"].astype(str)
    pivot = selected.pivot_table(index="manager_season", columns="position_group", values="xg_share", aggfunc="sum", fill_value=0)
    pivot = pivot.loc[selected.drop_duplicates("manager_season")["manager_season"].tolist()]
    pivot = pivot.reindex(sorted(pivot.columns), axis=1)
    fig = go.Figure(
        go.Heatmap(
            z=pivot.to_numpy() * 100, x=pivot.columns, y=pivot.index,
            colorscale=[[0, "#F8FAFC"], [0.45, "#F6C6C2"], [1, RED]],
            colorbar={"title": "xG share %"},
            hovertemplate="%{y}<br>%{x}<br>xG share: %{z:.1f}%<extra></extra>",
        )
    )
    _base_layout(fig, "Who took the xG? by manager-season", height=max(430, len(pivot) * 30))
    fig.update_xaxes(title=None, tickangle=-35)
    fig.update_yaxes(title=None, autorange="reversed")
    return fig


def manager_season_position_profile(table: pd.DataFrame) -> go.Figure:
    """Selected manager-season position profile: xG share with outcome context."""

    selected = table.sort_values("xg", ascending=True)
    fig = go.Figure(
        go.Bar(
            x=selected["xg_share"] * 100, y=selected["position_group"], orientation="h",
            marker_color=[TEAL if value >= 0 else RED for value in selected["goals_minus_xg"]],
            customdata=selected[["shots", "xg", "goals", "goals_minus_xg", "xg_per_shot"]].to_numpy(),
            hovertemplate=(
                "%{y}<br>xG share: %{x:.1f}%<br>Shots: %{customdata[0]:.0f}"
                "<br>xG: %{customdata[1]:.1f}<br>Goals: %{customdata[2]:.0f}"
                "<br>Goals - xG: %{customdata[3]:+.1f}<br>xG / shot: %{customdata[4]:.3f}<extra></extra>"
            ),
        )
    )
    _base_layout(fig, "Shooter-position profile (selected manager-season)", height=max(340, len(selected) * 36))
    fig.update_xaxes(title="Share of manager-season xG", ticksuffix="%")
    fig.update_yaxes(title=None)
    return fig


def manager_season_player_mix(table: pd.DataFrame) -> go.Figure:
    """Selected manager-season player xG share with residual encoded by colour."""

    selected = table.nlargest(10, "xg").sort_values("xg")
    fig = go.Figure(
        go.Bar(
            x=selected["xg_share"] * 100, y=selected["player"], orientation="h",
            marker_color=[TEAL if value >= 0 else RED for value in selected["goals_minus_xg"]],
            customdata=selected[["shots", "xg", "goals", "goals_minus_xg", "xg_per_shot"]].to_numpy(),
            hovertemplate=(
                "%{y}<br>xG share: %{x:.1f}%<br>Shots: %{customdata[0]:.0f}"
                "<br>xG: %{customdata[1]:.1f}<br>Goals: %{customdata[2]:.0f}"
                "<br>Goals - xG: %{customdata[3]:+.1f}<br>xG / shot: %{customdata[4]:.3f}<extra></extra>"
            ),
        )
    )
    _base_layout(fig, "Who received the xG? (selected manager-season)", height=max(360, len(selected) * 32))
    fig.update_xaxes(title="Share of manager-season xG", ticksuffix="%")
    fig.update_yaxes(title=None)
    return fig


def residual_contributors(table: pd.DataFrame, *, label_column: str, title: str) -> go.Figure:
    """Positive/negative goals-minus-xG contributions for a selected group."""

    selected = table.sort_values("goals_minus_xg").copy()
    labels = selected[label_column].astype(str).str.replace("_", " ").str.title()
    fig = go.Figure(
        go.Bar(
            x=selected["goals_minus_xg"], y=labels, orientation="h",
            marker_color=[TEAL if value >= 0 else RED for value in selected["goals_minus_xg"]],
            customdata=selected[["shots", "xg", "goals"]].to_numpy(),
            hovertemplate=(
                "%{y}<br>Goals - xG: %{x:+.2f}<br>Shots: %{customdata[0]:.0f}"
                "<br>xG: %{customdata[1]:.2f}<br>Goals: %{customdata[2]:.0f}<extra></extra>"
            ),
        )
    )
    _base_layout(fig, title, height=max(340, len(selected) * 27))
    fig.add_vline(x=0, line_color=MUTED, line_width=1)
    fig.update_xaxes(title="Goals - xG")
    fig.update_yaxes(title=None)
    return fig


def game_state_rates(table: pd.DataFrame) -> go.Figure:
    """Exposure-adjusted shot, xG and goal rates by game state."""

    fig = go.Figure()
    for metric, color, label in (
        ("shots_per_90", NAVY, "Shots / 90"),
        ("xg_per_90", BLUE, "xG / 90"),
        ("goals_per_90", RED, "Goals / 90"),
    ):
        fig.add_trace(
            go.Bar(
                x=table["game_state"], y=table[metric], name=label,
                marker_color=color, hovertemplate="%{x}<br>" + label + ": %{y:.2f}<extra></extra>",
            )
        )
    _base_layout(fig, "Exposure-adjusted game-state rates")
    fig.update_layout(barmode="group")
    fig.update_yaxes(title="Per 90 team minutes")
    return fig


def state_exposure(table: pd.DataFrame) -> go.Figure:
    """Share of selected-season match time spent in each score state."""

    states = [state for state in ("leading", "drawing", "trailing") if state in set(table["game_state"])]
    selected = table.set_index("game_state").reindex(states).reset_index()
    total = selected["exposure_minutes"].sum()
    selected["exposure_share"] = selected["exposure_minutes"] / total if total else 0
    fig = go.Figure(
        go.Bar(
            x=selected["game_state"], y=selected["exposure_share"],
            marker_color=[STATE_COLORS.get(state, MUTED) for state in selected["game_state"]],
            customdata=selected[["exposure_minutes"]].to_numpy(),
            hovertemplate="%{x}<br>Match time: %{y:.1%}<br>Minutes: %{customdata[0]:,.0f}<extra></extra>",
        )
    )
    _base_layout(fig, "Time spent by game state")
    fig.update_yaxes(title="Share of match time", tickformat=".0%")
    return fig


def shot_map(shots: pd.DataFrame) -> go.Figure:
    """Shot map with outcome colour and xG-scaled markers."""

    selected = shots.dropna(subset=["x_coordinate", "y_coordinate"]).copy()
    labels = selected.get("player", pd.Series("Unknown", index=selected.index)).fillna("Unknown")
    goals = selected.get("is_goal", pd.Series(False, index=selected.index)).fillna(False)
    outcomes = goals.map({True: "Goal", False: "No goal"})
    xg = selected["xg"].fillna(0).clip(lower=0)
    customdata = pd.DataFrame(
        {
            "player": labels,
            "xg": xg,
            "outcome": outcomes,
            "state": selected.get("game_state", pd.Series("Unknown", index=selected.index)),
            "minute": selected.get("minute", pd.Series(pd.NA, index=selected.index)),
        }
    ).to_numpy()
    fig = go.Figure(
        go.Scatter(
            x=selected["x_coordinate"], y=selected["y_coordinate"], mode="markers", name="Shots",
            marker={
                "size": 5 + xg * 28,
                "color": outcomes.map({"Goal": GOLD, "No goal": "#98A2B3"}),
                "line": {"color": "#FFFFFF", "width": 0.6},
                "opacity": 0.82,
            },
            customdata=customdata,
            hovertemplate=(
                "%{customdata[0]}<br>Minute: %{customdata[4]}<br>xG: %{customdata[1]:.3f}"
                "<br>Outcome: %{customdata[2]}<br>State: %{customdata[3]}<extra></extra>"
            ),
        )
    )
    pitch_lines = {"color": "#CBD5E1", "width": 1}
    fig.update_layout(
        shapes=[
            {"type": "rect", "x0": 0, "x1": 100, "y0": 0, "y1": 100, "line": pitch_lines},
            {"type": "line", "x0": 83.5, "x1": 83.5, "y0": 21.1, "y1": 78.9, "line": pitch_lines},
            {"type": "line", "x0": 83.5, "x1": 100, "y0": 21.1, "y1": 21.1, "line": pitch_lines},
            {"type": "line", "x0": 83.5, "x1": 100, "y0": 78.9, "y1": 78.9, "line": pitch_lines},
            {"type": "line", "x0": 94.3, "x1": 94.3, "y0": 36.8, "y1": 63.2, "line": pitch_lines},
            {"type": "line", "x0": 94.3, "x1": 100, "y0": 36.8, "y1": 36.8, "line": pitch_lines},
            {"type": "line", "x0": 94.3, "x1": 100, "y0": 63.2, "y1": 63.2, "line": pitch_lines},
        ]
    )
    _base_layout(fig, "Shot map - size is xG, gold markers are goals", height=510)
    fig.update_xaxes(range=[65, 101], visible=False)
    fig.update_yaxes(range=[0, 100], visible=False, scaleanchor="x", scaleratio=1)
    return fig


def calibration_curve(table: pd.DataFrame, *, title: str = "xG calibration") -> go.Figure:
    """Observed versus expected goal rate with confidence intervals when present."""

    error_y = None
    if {"ci_low", "ci_high"}.issubset(table.columns):
        error_y = {
            "type": "data",
            "array": (table["ci_high"] - table["observed_rate"]).clip(lower=0),
            "arrayminus": (table["observed_rate"] - table["ci_low"]).clip(lower=0),
            "visible": True,
            "color": MUTED,
        }
    manager_season = "manager_season" in table.columns
    hover = "Expected: %{x:.1%}<br>Observed: %{y:.1%}"
    if "shots" in table:
        shots_index = 1 if manager_season else 0
        hover += f"<br>Shots: %{{customdata[{shots_index}]:,.0f}}"
        custom_columns = ["shots"]
    else:
        custom_columns = []
    if manager_season:
        hover = "%{customdata[0]}<br>" + hover
        custom_columns = ["manager_season", *custom_columns]
    customdata = table[custom_columns].to_numpy() if custom_columns else None
    max_value = float(pd.concat([table["expected_rate"], table["observed_rate"]]).max())
    min_value = float(pd.concat([table["expected_rate"], table["observed_rate"]]).min())
    span = max_value - min_value
    padding = max(0.01, span * 0.20)
    axis_max = min(1.0, max_value + padding)
    axis_min = max(0.0, min_value - padding)
    mode = "markers" if manager_season else "markers+lines"
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=table["expected_rate"], y=table["observed_rate"], mode=mode, name="Observed",
            line={"color": RED, "width": 2}, marker={"size": 9, "color": RED},
            error_y=error_y, customdata=customdata, hovertemplate=hover + "<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[axis_min, axis_max], y=[axis_min, axis_max], mode="lines", name="Perfect calibration",
            line={"dash": "dash", "color": MUTED}, hoverinfo="skip",
        )
    )
    _base_layout(fig, title)
    fig.update_xaxes(title="Mean xG per shot", range=[axis_min, axis_max], tickformat=".0%")
    fig.update_yaxes(title="Observed conversion", range=[axis_min, axis_max], tickformat=".0%")
    return fig


def time_profile(table: pd.DataFrame) -> go.Figure:
    """xG and goals by match-time segment."""

    fig = go.Figure()
    fig.add_trace(go.Bar(x=table["time_segment"], y=table["xg"], name="xG", marker_color=BLUE))
    fig.add_trace(go.Scatter(x=table["time_segment"], y=table["goals"], name="Goals", mode="lines+markers", line={"color": RED, "width": 3}))
    _base_layout(fig, "Output by match-time segment")
    fig.update_yaxes(title="Goals / xG")
    return fig


def zone_profile(table: pd.DataFrame) -> go.Figure:
    """Shot volume and xG by derived location zone."""

    selected = table.sort_values("xg", ascending=True)
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=selected["location_zone"], x=selected["xg"], name="xG", orientation="h", marker_color=BLUE,
            hovertemplate="%{y}<br>xG: %{x:.1f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            y=selected["location_zone"], x=selected["shots"], name="Shots", mode="markers",
            marker={"color": RED, "size": 10, "symbol": "diamond"},
            hovertemplate="%{y}<br>Shots: %{x:,.0f}<extra></extra>",
        )
    )
    _base_layout(fig, "Shot-location profile")
    fig.update_xaxes(title="xG (bars) / shots (markers)")
    return fig


def player_contribution(table: pd.DataFrame, *, metric: str, title: str, label: str) -> go.Figure:
    """Ranked player contribution chart for shooting or direct chance creation."""

    selected = table.nlargest(12, metric).sort_values(metric)
    name_column = "player" if "player" in selected.columns else "assisting_player"
    fig = go.Figure(
        go.Bar(
            y=selected[name_column], x=selected[metric], orientation="h", marker_color=RED,
            customdata=selected[["shots"]].to_numpy() if "shots" in selected.columns else None,
            hovertemplate="%{y}<br>" + label + ": %{x:.1f}<extra></extra>",
        )
    )
    _base_layout(fig, title)
    fig.update_xaxes(title=label)
    return fig


def manager_scatter(table: pd.DataFrame) -> go.Figure:
    """Manager-season comparison, sized by matches and coloured by finishing residual."""

    labels = table["manager"].fillna("Unknown").astype(str) + " - " + table["season"].astype(str)
    fig = go.Figure(
        go.Scatter(
            x=table["xg_per_match"], y=table["goals_per_match"], mode="markers+text", text=labels,
            textposition="top center", textfont={"size": 9},
            marker={
                "size": (table["matches"].clip(lower=1) ** 0.5) * 5 + 7,
                "color": table["goals_minus_xg"], "colorscale": [[0, RED], [0.5, "#F6C6C2"], [1, TEAL]],
                "showscale": True, "colorbar": {"title": "Goals - xG"}, "line": {"color": "white", "width": 1},
            },
            customdata=table[["matches", "shots", "goals_minus_xg"]].to_numpy(),
            hovertemplate=("%{text}<br>xG / match: %{x:.2f}<br>Goals / match: %{y:.2f}"
                           "<br>Matches: %{customdata[0]:.0f}<br>Shots: %{customdata[1]:.0f}"
                           "<br>Goals - xG: %{customdata[2]:+.1f}<extra></extra>"),
        )
    )
    _base_layout(fig, "Manager-season output (descriptive)", height=440)
    fig.update_xaxes(title="xG per match")
    fig.update_yaxes(title="Goals per match")
    return fig


def league_benchmark(table: pd.DataFrame, peers: list[str]) -> go.Figure:
    """Selected-season Premier League xG-per-match distribution."""

    selected = table.sort_values("xg_per_match", ascending=True).copy()
    colors = [RED if is_united else (GOLD if team in peers else "#CBD5E1") for team, is_united in zip(selected["team"], selected["is_manchester_united"])]
    fig = go.Figure(
        go.Scatter(
            x=selected["xg_per_match"], y=selected["team"], mode="markers", marker={"size": 11, "color": colors},
            customdata=selected[["xg_rank", "goals_per_match", "matches"]].to_numpy(),
            hovertemplate=("%{y}<br>xG / match: %{x:.2f}<br>Rank: %{customdata[0]:.0f}"
                           "<br>Goals / match: %{customdata[1]:.2f}<br>Matches: %{customdata[2]:.0f}<extra></extra>"),
        )
    )
    _base_layout(fig, "Premier League xG per match benchmark", height=560)
    fig.update_xaxes(title="xG per match")
    return fig
