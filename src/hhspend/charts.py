"""Plotly charts shared by the notebooks and the Streamlit app.

Palette: validated reference palette (blue / orange categorical slots 1-2,
blue sequential ramp, gray neutral). Text stays in ink colours, not series colours.
"""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio

SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK_2 = "#52514e"
GRID = "#e6e5e1"
BLUE = "#2a78d6"
ORANGE = "#eb6834"
AQUA = "#1baf7a"
NEUTRAL = "#b4b2ab"
SEQ_BLUE = ["#cde2fb", "#86b6ef", "#3987e5", "#1c5cab", "#0d366b"]

GROUP_COLORS = {"B40": BLUE, "M40": AQUA, "T20": ORANGE}
BASKET_COLORS = {"All households": NEUTRAL, "Low-income (<RM3k)": BLUE}

pio.templates["hhspend"] = go.layout.Template(
    layout=dict(
        font=dict(family="Inter, Segoe UI, Arial, sans-serif", size=13, color=INK),
        paper_bgcolor=SURFACE,
        plot_bgcolor=SURFACE,
        title=dict(font=dict(size=16, color=INK), x=0, xanchor="left"),
        xaxis=dict(
            gridcolor=GRID,
            zerolinecolor=INK_2,
            linecolor=GRID,
            tickfont_color=INK_2,
            automargin=True,
        ),
        yaxis=dict(
            gridcolor=GRID,
            zerolinecolor=INK_2,
            linecolor=GRID,
            tickfont_color=INK_2,
            automargin=True,
        ),
        legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, title_text=""),
        margin=dict(l=20, r=30, t=80, b=50),
        bargap=0.25,
        hoverlabel=dict(bgcolor="white", font_color=INK),
    )
)
pio.templates.default = "hhspend"


def real_income_growth(g: pd.DataFrame, start: int, end: int) -> go.Figure:
    """Diverging horizontal bar: real median income growth by state."""
    d = g.sort_values("growth_pct")
    colors = [BLUE if v >= 0 else ORANGE for v in d["growth_pct"]]
    colors = [NEUTRAL if s == "Malaysia" else c for s, c in zip(d["state"], colors, strict=True)]
    fig = go.Figure(
        go.Bar(
            x=d["growth_pct"],
            y=d["state"],
            orientation="h",
            marker=dict(color=colors, cornerradius=4),
            text=[f"{v:+.1f}%" for v in d["growth_pct"]],
            textposition="outside",
            cliponaxis=False,
            textfont_color=INK_2,
            hovertemplate="%{y}<br>Real growth: %{x:.1f}%<extra></extra>",
        )
    )
    fig.update_layout(
        title=f"Real median household income growth, {start}→{end} ({end} prices)",
        xaxis_title="% change after inflation (state CPI)",
        height=560,
        showlegend=False,
    )
    return fig


def spending_mix(exp: pd.DataFrame) -> go.Figure:
    """Grouped bar: share of wallet by category, B40 vs M40 vs T20."""
    order = (
        exp[exp.income_group == "B40"]
        .sort_values("share", ascending=True)["division_name"]
        .tolist()
    )
    d = exp.assign(share_pct=exp["share"] * 100)
    fig = px.bar(
        d,
        x="share_pct",
        y="division_name",
        color="income_group",
        barmode="group",
        orientation="h",
        category_orders={"division_name": order[::-1], "income_group": ["B40", "M40", "T20"]},
        color_discrete_map=GROUP_COLORS,
        custom_data=["income_group", "rm_per_month"],
    )
    fig.update_traces(
        marker_cornerradius=4,
        marker_line=dict(color=SURFACE, width=2),
        hovertemplate="%{y}<br>%{customdata[0]}: %{x:.1f}% (RM%{customdata[1]:,.0f}/mo)"
        "<extra></extra>",
    )
    fig.update_layout(
        title="Share of household spending by category, 2024",
        xaxis_title="% of monthly consumption spending",
        yaxis_title=None,
        height=620,
    )
    return fig


def share_gap(gap: pd.DataFrame) -> go.Figure:
    d = gap.sort_values("gap_pp")
    colors = [BLUE if v >= 0 else ORANGE for v in d["gap_pp"]]
    fig = go.Figure(
        go.Bar(
            x=d["gap_pp"],
            y=d["division_name"],
            orientation="h",
            marker=dict(color=colors, cornerradius=4),
            text=[f"{v:+.1f}" for v in d["gap_pp"]],
            textposition="outside",
            cliponaxis=False,
            textfont_color=INK_2,
            hovertemplate="%{y}<br>B40 minus T20: %{x:.1f} pp<extra></extra>",
        )
    )
    fig.update_layout(
        title="Where B40 spend a bigger share than T20 (percentage points)",
        xaxis_title="B40 share − T20 share (pp). Right = bigger slice for B40",
        height=520,
        showlegend=False,
    )
    return fig


def cpi_baskets(cpi_monthly: pd.DataFrame, division: str = "overall", start: str = "2019-01-01"):
    d = cpi_monthly[(cpi_monthly.division == division) & (cpi_monthly.date >= start)].copy()
    base = d[d.date == pd.Timestamp(start)].set_index("basket")["index"]
    d["rebased"] = d["index"] / d["basket"].map(base) * 100
    name = d["division_name"].iloc[0]
    fig = px.line(d, x="date", y="rebased", color="basket", color_discrete_map=BASKET_COLORS)
    fig.update_traces(line_width=2, hovertemplate="%{x|%b %Y}: %{y:.1f}<extra></extra>")
    fig.update_layout(
        title=f"CPI, {name}: low-income vs all households (Jan {start[:4]} = 100)",
        xaxis_title=None,
        yaxis_title=f"Index, Jan {start[:4]} = 100",
        hovermode="x unified",
        height=420,
    )
    return fig


def inflation_pain(pain: pd.DataFrame, group: str = "B40") -> go.Figure:
    d = pain.sort_values("contribution_pp")
    fig = go.Figure(
        go.Bar(
            x=d["contribution_pp"],
            y=d["division_name"],
            orientation="h",
            marker=dict(
                color=[BLUE if v >= 0 else NEUTRAL for v in d["contribution_pp"]], cornerradius=4
            ),
            customdata=d[["change_pct", "share"]],
            text=[f"{v:.0f}%" for v in d["pct_of_increase"]],
            textposition="outside",
            cliponaxis=False,
            textfont_color=INK_2,
            hovertemplate="%{y}<br>Price change: %{customdata[0]:.1f}%"
            "<br>Share of wallet: %{customdata[1]:.1%}<extra></extra>",
        )
    )
    fig.update_layout(
        title=f"What drove the {group} cost-of-living rise (label = % of total increase)",
        xaxis_title="Contribution to basket cost increase (pp) = wallet share × price change",
        height=520,
        showlegend=False,
    )
    return fig


def opportunity_scatter(score: pd.DataFrame, top_n: int = 15) -> go.Figure:
    d = score.copy()
    d["label"] = d["district"].where(d["rank"] <= top_n, "")
    fig = px.scatter(
        d,
        x="income_median",
        y="poverty",
        color="score",
        color_continuous_scale=SEQ_BLUE,
        hover_name="district",
        hover_data={"state": True, "income_growth_pct": ":.1f", "score": ":.2f", "label": False},
        text="label",
    )
    fig.update_traces(
        marker=dict(size=10, line=dict(color=SURFACE, width=2)),
        textposition="top center",
        textfont=dict(size=10, color=INK_2),
    )
    fig.update_layout(
        title=f"Districts by median income and poverty (top {top_n} opportunity scores labelled)",
        xaxis_title="Median household income, 2024 (RM/month)",
        yaxis_title="Absolute poverty rate, 2024 (%)",
        coloraxis_colorbar=dict(title="Score"),
        height=560,
    )
    return fig


def opportunity_top(score: pd.DataFrame, n: int = 15) -> go.Figure:
    d = score.nsmallest(n, "rank").sort_values("score")
    d = d.assign(label=d["district"] + " (" + d["state"] + ")")
    fig = go.Figure(
        go.Bar(
            x=d["score"],
            y=d["label"],
            orientation="h",
            marker=dict(color=BLUE, cornerradius=4),
            customdata=d[["income_median", "poverty", "income_growth_pct"]],
            hovertemplate="%{y}<br>Score %{x:.2f}<br>Median RM%{customdata[0]:,.0f}"
            "<br>Poverty %{customdata[1]:.1f}%<br>Income growth %{customdata[2]:.1f}%"
            "<extra></extra>",
        )
    )
    fig.update_layout(
        title=f"Top {n} districts for a mass-market fintech (opportunity score)",
        xaxis=dict(title="Score (0–1)", range=[0, 1]),
        height=520,
        showlegend=False,
    )
    return fig
