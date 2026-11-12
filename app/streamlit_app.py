"""Streamlit dashboard: Malaysian household income, spending and inflation.

Run locally:  uv run streamlit run app/streamlit_app.py
Reads the committed tidy tables in data/processed/ (no download at startup).
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))  # works on Streamlit Cloud without installing the package

from hhspend import charts  # noqa: E402
from hhspend import metrics as m  # noqa: E402

PROCESSED = ROOT / "data" / "processed"

st.set_page_config(page_title="MY Household Spending", page_icon="📊", layout="wide")


@st.cache_data
def load() -> dict[str, pd.DataFrame]:
    def read(name: str, **kw) -> pd.DataFrame:
        return pd.read_csv(PROCESSED / f"{name}.csv", **kw)

    return {
        "income": read("income_state"),
        "cpi_a": read("cpi_state_annual", dtype={"division": str}),
        "cpi_m": read("cpi_monthly", dtype={"division": str}, parse_dates=["date"]),
        "exp": read("expenditure_by_group", dtype={"division": str}),
        "district": read("district"),
        "profile": read("state_profile"),
    }


d = load()
real = m.real_income(d["income"], d["cpi_a"], base_year=2024)
latest = d["cpi_m"]["date"].max()

st.title("Malaysian households: income, spending and inflation")
st.caption(
    f"Official DOSM data (HIES 2016–2024, HES 2024, CPI to {latest:%b %Y}). "
    "Source and method: [GitHub repo](https://github.com/zeeqy/my-household-spending)."
)

tab1, tab2, tab3, tab4 = st.tabs(
    ["1 · Real income", "2 · Spending mix", "3 · Inflation pain", "4 · Fintech opportunity"]
)

# ---------- Q1 ----------
with tab1:
    st.subheader("Which states saw real income growth, and which went backwards?")
    years = sorted(real["year"].unique())
    c1, c2 = st.columns(2)
    start = c1.selectbox("From survey year", years[:-1], index=years.index(2019))
    end_opts = [y for y in years if y > start]
    end = c2.selectbox("To survey year", end_opts, index=len(end_opts) - 1)
    g = m.growth(real, "real_income_median", start, end)
    nat = g.set_index("state").loc["Malaysia"]
    fell = g[(g.growth_pct < 0) & (g.state != "Malaysia")]["state"].tolist()
    k1, k2, k3 = st.columns(3)
    k1.metric("Malaysia real median growth", f"{nat.growth_pct:+.1f}%")
    k2.metric("Per year (CAGR)", f"{nat.cagr_pct:+.1f}%")
    k3.metric("States that fell in real terms", len(fell))
    st.plotly_chart(charts.real_income_growth(g, start, end), width="stretch")
    if fell:
        st.markdown(f"**Went backwards:** {', '.join(fell)}.")
    st.markdown(
        "Income is deflated by each state's own CPI and shown in 2024 RM. "
        "2019→2024: KL and Putrajaya fell in real terms, while poorer east-coast states "
        "grew fastest after 2022."
    )
    with st.expander("Data table"):
        st.dataframe(g.round(1), hide_index=True, width="stretch")

# ---------- Q2 ----------
with tab2:
    st.subheader("How does the spending mix differ between B40 and T20?")
    exp = d["exp"]
    totals = exp.groupby("income_group")["rm_per_month"].sum()
    ess = exp[exp.division.isin(["01", "04", "06", "07"])].groupby("income_group")["share"].sum()
    k1, k2, k3 = st.columns(3)
    k1.metric("B40 spend / month", f"RM{totals['B40']:,.0f}")
    k2.metric(
        "T20 spend / month", f"RM{totals['T20']:,.0f}", f"{totals['T20'] / totals['B40']:.1f}×"
    )
    k3.metric("Essentials share: B40 vs T20", f"{ess['B40']:.0%} vs {ess['T20']:.0%}")
    c1, c2 = st.columns(2)
    c1.plotly_chart(charts.spending_mix(exp), width="stretch")
    gap = m.share_gap(exp)
    c2.plotly_chart(charts.share_gap(gap), width="stretch")
    st.markdown(
        "B40 households spend **twice the share on food at home** (22% vs 11%). "
        "They spend only **2.3% on insurance & financial services vs 6.6% for T20**, "
        "the biggest gap in T20's favour."
    )
    with st.expander("Data table"):
        st.dataframe(gap, hide_index=True, width="stretch")

# ---------- Q3 ----------
with tab3:
    st.subheader("Which CPI categories hurt lower-income households most?")
    months = pd.date_range("2015-01-01", latest - pd.DateOffset(months=12), freq="MS")
    start_m = st.select_slider(
        "Measure price change from",
        options=list(months),
        value=pd.Timestamp("2019-01-01"),
        format_func=lambda x: x.strftime("%b %Y"),
    )
    s = start_m.strftime("%Y-%m-%d")
    pain = m.inflation_pain(d["cpi_m"], d["exp"], start=s)
    top3 = pain.head(3)
    k1, k2, k3 = st.columns(3)
    infl = m.inflation_since(d["cpi_m"], s)
    ov = infl[infl.division == "overall"].set_index("basket")["change_pct"]
    k1.metric("Low-income CPI change", f"{ov['Low-income (<RM3k)']:+.1f}%")
    k2.metric("All-household CPI change", f"{ov['All households']:+.1f}%")
    k3.metric("Top 3 categories' share of B40 increase", f"{top3.pct_of_increase.sum():.0f}%")
    c1, c2 = st.columns(2)
    c1.plotly_chart(charts.inflation_pain(pain), width="stretch")
    names = d["cpi_m"][["division", "division_name"]].drop_duplicates()
    pick = c2.selectbox(
        "Compare baskets for category",
        names["division"],
        format_func=lambda x: names.set_index("division").loc[x, "division_name"],
        index=int((names["division"] == "11").to_numpy().argmax()),
    )
    c2.plotly_chart(charts.cpi_baskets(d["cpi_m"], pick, s), width="stretch")
    st.markdown(
        "Contribution = B40 share of wallet × price change in DOSM's low-income CPI. "
        "Since 2019, **eating out, food at home and housing** account for about three-quarters "
        "of the B40 cost-of-living rise."
    )
    with st.expander("Data table"):
        st.dataframe(pain.round(2), hide_index=True, width="stretch")

# ---------- Q4 ----------
with tab4:
    st.subheader("Where would a fintech find the most underserved users?")
    c1, c2, c3, c4 = st.columns(4)
    wi = c1.slider("Weight: low income", 0.0, 1.0, 0.4, 0.05)
    wp = c2.slider("Weight: poverty", 0.0, 1.0, 0.3, 0.05)
    ws = c3.slider("Weight: income stagnation", 0.0, 1.0, 0.3, 0.05)
    n = c4.slider("Top N", 5, 30, 15)
    tot = wi + wp + ws
    if tot == 0:
        st.warning("Set at least one weight above zero.")
        st.stop()
    w = {"low_income": wi / tot, "poverty": wp / tot, "income_stagnation": ws / tot}
    score = m.opportunity_score(d["district"], w)
    top = score.nsmallest(n, "rank")
    k1, k2 = st.columns(2)
    k1.metric(f"Top {n} in Sabah or Sarawak", int(top.state.isin(["Sabah", "Sarawak"]).sum()))
    k2.metric("#1 district", f"{top.iloc[0].district} ({top.iloc[0].state})")
    c1, c2 = st.columns(2)
    c1.plotly_chart(charts.opportunity_top(score, n), width="stretch")
    c2.plotly_chart(charts.opportunity_scatter(score, min(n, 12)), width="stretch")
    st.markdown(
        "A screening heuristic, not a demand forecast. Whatever the weights, Sabah and Sarawak "
        "dominate. Their household internet access is also the lowest (~92%), so a product there "
        "needs low-bandwidth design and agent cash-in. **e-wallet + micro-savings** fit best. "
        "**BNPL** is risky for households spending ~60% on essentials."
    )
    with st.expander("Data table"):
        st.dataframe(
            top[
                [
                    "rank",
                    "state",
                    "district",
                    "score",
                    "income_median",
                    "poverty",
                    "income_growth_pct",
                ]
            ].round(2),
            hide_index=True,
            width="stretch",
        )
