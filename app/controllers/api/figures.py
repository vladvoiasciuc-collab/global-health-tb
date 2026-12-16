"""Presentation: the analysis results as Plotly figures.

A Plotly figure is a JSON document with two parts: ``data``, a list of
traces (scatter, bar, ...), and ``layout`` (axes, titles, legend). The
Python library builds it here; plotly.js draws it in the browser as it is
and adds zoom, hover and the export to PNG. The service computes the numbers
and knows nothing about colors or axes.
"""

import json
from itertools import cycle
from typing import Any

import plotly.graph_objects as go

from app.domain import IndicatorInfo, Trends

# The same eight colors as the lab 4 chart (period_averages.html), starting
# with the site's orange and gray.
PALETTE = (
    "#e67e22",
    "#555555",
    "#2c7fb8",
    "#27ae60",
    "#c0392b",
    "#8e44ad",
    "#b7950b",
    "#16a085",
)
TEXT = "#333333"
GRID = "#dddddd"
CHART_HEIGHT_PX = 440
LAYOUT: dict[str, Any] = {
    "height": CHART_HEIGHT_PX,
    "margin": {"l": 70, "r": 20, "t": 20, "b": 60},
    "paper_bgcolor": "#ffffff",
    "plot_bgcolor": "#ffffff",
    "font": {"family": "Verdana, Geneva, Tahoma, sans-serif", "size": 12, "color": TEXT},
    "legend": {"orientation": "h", "y": -0.18},
    "xaxis": {"gridcolor": GRID, "zeroline": False, "linecolor": "#999999"},
    "yaxis": {"gridcolor": GRID, "zeroline": False, "linecolor": "#999999"},
}


def to_json(figure: go.Figure) -> dict[str, Any]:
    # to_json() converts NumPy values; json.loads() gives plain dicts.
    return json.loads(figure.to_json())


def axis_title(indicator: IndicatorInfo) -> str:
    """The name with the unit, unless the name already says it
    ("TB incidence (per 100 000 population)")."""
    if not indicator.unit or indicator.unit in indicator.name:
        return indicator.name
    return f"{indicator.name} ({indicator.unit})"


def trend_lines(trends: Trends) -> dict[str, Any]:
    """The yearly values as points and each country's fitted OLS line dashed,
    in the same color, so the chart and the table show the same model."""
    figure = go.Figure()
    for trend, color in zip(trends.trends, cycle(PALETTE)):
        figure.add_trace(
            go.Scatter(
                x=[point.year for point in trend.points],
                y=[point.value for point in trend.points],
                mode="markers",
                name=trend.country_name,
                legendgroup=trend.country_iso3,
                marker={"color": color, "size": 7},
                hovertemplate=f"{trend.country_name} %{{x}}: %{{y:.1f}}<extra></extra>",
            )
        )
        first_and_last_year = [trend.first_year, trend.last_year]
        figure.add_trace(
            go.Scatter(
                x=first_and_last_year,
                y=[trend.intercept + trend.slope.value * year for year in first_and_last_year],
                mode="lines",
                name=f"{trend.country_name}: {trend.slope.value:+.2f} per year",
                legendgroup=trend.country_iso3,
                showlegend=False,
                line={"color": color, "dash": "dash", "width": 2},
                hoverinfo="skip",
            )
        )
    figure.update_layout(**LAYOUT, xaxis_title="Year", yaxis_title=axis_title(trends.indicator))
    return to_json(figure)
