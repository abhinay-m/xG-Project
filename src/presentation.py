"""Plotly presentation builders for the xG dashboard."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go


def finishing_trend(table: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=table["season"], y=table["xg"], name="xG", mode="lines+markers"))
    fig.add_trace(go.Scatter(x=table["season"], y=table["goals"], name="Goals", mode="lines+markers"))
    fig.update_layout(title="Goals versus xG by season", xaxis_title="Season", yaxis_title="Goals")
    return fig


def game_state_rates(table: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    for metric in ("shots_per_90", "xg_per_90", "goals_per_90"):
        fig.add_trace(go.Bar(x=table["game_state"], y=table[metric], name=metric.replace("_", " ").title()))
    fig.update_layout(title="Exposure-adjusted game-state rates", barmode="group", yaxis_title="Per 90")
    return fig


def shot_map(shots: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=shots["x_coordinate"], y=shots["y_coordinate"], mode="markers",
        marker={"size": 7, "color": shots["xg"].fillna(0), "colorscale": "YlOrRd", "showscale": True, "colorbar": {"title": "xG"}},
        text=shots.get("player"), customdata=shots[["xg", "is_goal"]].to_numpy(),
        hovertemplate="%{text}<br>xG=%{customdata[0]:.3f}<br>Goal=%{customdata[1]}<extra></extra>",
        name="Shots",
    ))
    fig.update_layout(
        title="Manchester United shot map", xaxis={"range": [0, 100], "title": "Attacking direction →"},
        yaxis={"range": [0, 100], "title": "Pitch width", "scaleanchor": "x"},
        template="plotly_white",
    )
    return fig


def calibration_curve(table: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=table["expected_rate"], y=table["observed_rate"], mode="markers+lines", name="Observed"))
    fig.add_trace(go.Scatter(x=[0, 1], y=[0, 1], mode="lines", name="Perfect calibration", line={"dash": "dash"}))
    fig.update_layout(title="xG calibration", xaxis_title="Expected goal rate", yaxis_title="Observed goal rate")
    return fig
