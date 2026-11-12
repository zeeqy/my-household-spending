"""Analysis metrics. Pure functions over the tidy tables, so they are easy to test."""

from __future__ import annotations

import pandas as pd


def real_income(
    income: pd.DataFrame, cpi_annual: pd.DataFrame, base_year: int = 2024
) -> pd.DataFrame:
    """Deflate nominal income by each state's own overall CPI, expressed in base-year RM.

    real = nominal * CPI[state, base_year] / CPI[state, year]
    """
    cpi = cpi_annual[cpi_annual["division"] == "overall"][["state", "year", "index"]]
    base = cpi[cpi["year"] == base_year][["state", "index"]].rename(columns={"index": "base"})
    df = income.merge(cpi, on=["state", "year"], how="left").merge(base, on="state", how="left")
    if df["index"].isna().any():
        missing = df.loc[df["index"].isna(), ["state", "year"]].drop_duplicates()
        raise ValueError(f"No CPI for: {missing.to_dict('records')}")
    factor = df["base"] / df["index"]
    df["real_income_median"] = (df["income_median"] * factor).round(0)
    df["real_income_mean"] = (df["income_mean"] * factor).round(0)
    return df.drop(columns=["index", "base"])


def growth(df: pd.DataFrame, value: str, start: int, end: int, by: str = "state") -> pd.DataFrame:
    """Total and annualised (CAGR) growth of `value` between two years, per group."""
    wide = df.pivot(index=by, columns="year", values=value)[[start, end]]
    out = pd.DataFrame(index=wide.index)
    out[f"{value}_{start}"] = wide[start]
    out[f"{value}_{end}"] = wide[end]
    out["growth_pct"] = (wide[end] / wide[start] - 1) * 100
    out["cagr_pct"] = ((wide[end] / wide[start]) ** (1 / (end - start)) - 1) * 100
    return out.reset_index().sort_values("growth_pct", ascending=False)


def share_gap(exp: pd.DataFrame, low: str = "B40", high: str = "T20") -> pd.DataFrame:
    """Share of wallet per division for two income groups, and the gap in percentage points."""
    w = exp.pivot(index=["division", "division_name"], columns="income_group", values="share")
    out = (w[[low, high]] * 100).round(2)
    out["gap_pp"] = (out[low] - out[high]).round(2)
    return out.reset_index().sort_values("gap_pp", ascending=False)


def inflation_since(cpi_monthly: pd.DataFrame, start: str, end: str | None = None) -> pd.DataFrame:
    """% price change per division and basket between two months (end defaults to latest)."""
    df = cpi_monthly.copy()
    end_ts = pd.Timestamp(end) if end else df["date"].max()
    a = df[df["date"] == pd.Timestamp(start)].set_index(["basket", "division"])["index"]
    b = df[df["date"] == end_ts].set_index(["basket", "division"])["index"]
    out = ((b / a - 1) * 100).rename("change_pct").reset_index()
    names = df[["division", "division_name"]].drop_duplicates()
    return out.merge(names, on="division")


def inflation_pain(
    cpi_monthly: pd.DataFrame, exp: pd.DataFrame, start: str, group: str = "B40"
) -> pd.DataFrame:
    """Contribution of each division to a group's cost-of-living increase.

    contribution_pp = share_of_wallet(group) * price_change(low-income CPI)
    It answers "which price rises cost this group the most", not just "which rose fastest".
    """
    infl = inflation_since(cpi_monthly, start)
    infl = infl[(infl["basket"] == "Low-income (<RM3k)") & (infl["division"] != "overall")]
    share = exp[exp["income_group"] == group][["division", "share", "rm_per_month"]]
    df = infl.merge(share, on="division")
    df["contribution_pp"] = df["share"] * df["change_pct"]
    df["extra_rm_per_month"] = df["rm_per_month"] * df["change_pct"] / 100
    total = df["contribution_pp"].sum()
    df["pct_of_increase"] = df["contribution_pp"] / total * 100
    return df.sort_values("contribution_pp", ascending=False)


def minmax(s: pd.Series, invert: bool = False) -> pd.Series:
    """Scale to 0..1. invert=True makes low raw values score high."""
    rng = s.max() - s.min()
    scaled = (s - s.min()) / rng if rng else s * 0.0
    return 1 - scaled if invert else scaled


DEFAULT_WEIGHTS = {"low_income": 0.4, "poverty": 0.3, "income_stagnation": 0.3}


def opportunity_score(
    district: pd.DataFrame, weights: dict[str, float] | None = None, year: int = 2024
) -> pd.DataFrame:
    """Score districts for a mass-market fintech (e-wallet / micro-savings / BNPL).

    Signals (each scaled 0..1, higher = more underserved):
      low_income        : low median household income
      poverty           : high absolute poverty rate
      income_stagnation : low nominal median income growth since the previous survey
    The score is a weighted average. It is a screening heuristic, not a demand forecast.
    """
    w = weights or DEFAULT_WEIGHTS
    if abs(sum(w.values()) - 1) > 1e-9:
        raise ValueError("weights must sum to 1")
    cur = district[district["year"] == year].set_index(["state", "district"])
    prev_year = district.loc[district["year"] < year, "year"].max()
    prev = district[district["year"] == prev_year].set_index(["state", "district"])
    out = cur[["income_median", "poverty", "gini", "expenditure_mean"]].copy()
    out["income_growth_pct"] = (cur["income_median"] / prev["income_median"] - 1) * 100
    out = out.dropna(subset=["income_growth_pct"])
    out["s_low_income"] = minmax(out["income_median"], invert=True)
    out["s_poverty"] = minmax(out["poverty"])
    out["s_income_stagnation"] = minmax(out["income_growth_pct"], invert=True)
    out["score"] = sum(w[k] * out[f"s_{k}"] for k in w)
    out["rank"] = out["score"].rank(ascending=False, method="min").astype(int)
    return out.reset_index().sort_values("rank")
