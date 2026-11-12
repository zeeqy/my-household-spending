"""Export a Power BI star schema as CSVs to powerbi/csv/.

Facts                     grain
  fact_income             state x survey year
  fact_district           district x survey year (Q4 page)
  fact_expenditure        income decile x category (HES 2024)
  fact_cpi                month x state x category x basket
Dimensions
  dim_state, dim_date, dim_category, dim_income_group

Keys are plain integers/codes so relationships are single-column, one-to-many.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from hhspend import clean
from hhspend.fetch import ROOT, fetch

OUT = ROOT / "powerbi" / "csv"
NATIONAL = "Malaysia"


def dim_state(profile: pd.DataFrame) -> pd.DataFrame:
    df = profile.copy()
    nat = pd.DataFrame(
        [
            {
                "state": NATIONAL,
                "region": "National",
                "population": df["population"].sum(),
                "households": df["households"].sum(),
                "internet_access_pct": None,
            }
        ]
    )
    df = pd.concat([df.sort_values("state"), nat], ignore_index=True)
    df.insert(0, "state_key", range(1, len(df) + 1))
    df["is_national"] = df["state"] == NATIONAL
    return df


def dim_date(start: str = "2010-01-01", end: str = "2026-12-01") -> pd.DataFrame:
    """Monthly calendar (CPI grain). Survey facts point at January of their year."""
    d = pd.DataFrame({"date": pd.date_range(start, end, freq="MS")})
    # extend back for 2016 income survey (already inside range) - nothing else needed
    d["date_key"] = d["date"].dt.strftime("%Y%m%d").astype(int)
    d["year"] = d["date"].dt.year
    d["quarter"] = "Q" + d["date"].dt.quarter.astype(str)
    d["month_num"] = d["date"].dt.month
    d["month_name"] = d["date"].dt.strftime("%b")
    d["year_month"] = d["date"].dt.strftime("%Y-%m")
    d["is_survey_year"] = d["year"].isin(clean.INCOME_YEARS)
    return d[
        [
            "date_key",
            "date",
            "year",
            "quarter",
            "month_num",
            "month_name",
            "year_month",
            "is_survey_year",
        ]
    ]


def dim_category() -> pd.DataFrame:
    rows = [
        {
            "category_key": code,
            "category_name": name,
            "is_essential": code in clean.ESSENTIAL,
            "level": "Total" if code == "overall" else "Division",
            "sort_order": 99 if code == "overall" else int(code),
        }
        for code, name in clean.DIVISIONS.items()
    ]
    return pd.DataFrame(rows)


def dim_income_group() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "income_group": ["B40", "M40", "T20"],
            "description": ["Bottom 40%", "Middle 40%", "Top 20%"],
            "sort_order": [1, 2, 3],
        }
    )


def _date_key(year: pd.Series) -> pd.Series:
    return (year.astype(int) * 10000 + 101).astype(int)


def fact_income(states: pd.DataFrame, cpi_annual: pd.DataFrame) -> pd.DataFrame:
    inc = clean.income_state()
    hies = fetch("hies_state").assign(year=lambda d: pd.to_datetime(d["date"]).dt.year)
    hies = hies[["state", "year", "expenditure_mean", "gini", "poverty"]]
    df = inc.merge(hies, on=["state", "year"], how="left")
    cpi = cpi_annual[cpi_annual.division == "overall"][["state", "year", "index"]]
    df = df.merge(cpi.rename(columns={"index": "cpi_annual_avg"}), on=["state", "year"], how="left")
    df = df.merge(states[["state", "state_key"]], on="state")
    df["date_key"] = _date_key(df["year"])
    return df[
        [
            "state_key",
            "date_key",
            "income_mean",
            "income_median",
            "expenditure_mean",
            "gini",
            "poverty",
            "cpi_annual_avg",
        ]
    ]


def fact_district(states: pd.DataFrame) -> pd.DataFrame:
    d = clean.district().merge(states[["state", "state_key"]], on="state")
    d["date_key"] = _date_key(d["year"])
    return d[
        [
            "state_key",
            "district",
            "date_key",
            "income_mean",
            "income_median",
            "expenditure_mean",
            "gini",
            "poverty",
        ]
    ]


def fact_expenditure() -> pd.DataFrame:
    raw = pd.read_csv(clean.MANUAL / "hes2024_expenditure_by_decile.csv", dtype={"division": str})
    raw = raw[raw["division"] != "overall"]
    long = raw.melt(
        id_vars="division",
        value_vars=list(clean.DECILE_GROUP),
        var_name="decile",
        value_name="rm_per_month",
    )
    long["decile_num"] = long["decile"].str[1:].astype(int)
    long["income_group"] = long["decile"].map(clean.DECILE_GROUP)
    long["date_key"] = 20240101
    return long.rename(columns={"division": "category_key"})[
        ["date_key", "category_key", "decile_num", "income_group", "rm_per_month"]
    ]


def fact_cpi(states: pd.DataFrame) -> pd.DataFrame:
    st = fetch("cpi_state").assign(basket="All households")
    hl = fetch("cpi_headline").assign(basket="All households", state=NATIONAL)
    lo = fetch("cpi_lowincome").assign(basket="Low-income", state=NATIONAL)
    df = pd.concat([st, hl, lo], ignore_index=True)
    df["date"] = pd.to_datetime(df["date"])
    df = df[df["date"] >= "2010-01-01"]
    df["date_key"] = df["date"].dt.strftime("%Y%m%d").astype(int)
    df = df.merge(states[["state", "state_key"]], on="state")
    return df.rename(columns={"division": "category_key", "index": "cpi_index"})[
        ["date_key", "state_key", "category_key", "basket", "cpi_index"]
    ]


def export(out: Path = OUT) -> dict[str, pd.DataFrame]:
    out.mkdir(parents=True, exist_ok=True)
    states = dim_state(clean.state_profile())
    cpi_annual = clean.cpi_state_annual()
    tables = {
        "dim_state": states,
        "dim_date": dim_date(),
        "dim_category": dim_category(),
        "dim_income_group": dim_income_group(),
        "fact_income": fact_income(states, cpi_annual),
        "fact_district": fact_district(states),
        "fact_expenditure": fact_expenditure(),
        "fact_cpi": fact_cpi(states),
    }
    for name, df in tables.items():
        df.to_csv(out / f"{name}.csv", index=False, date_format="%Y-%m-%d", lineterminator="\n")
    return tables


if __name__ == "__main__":
    for k, v in export().items():
        print(f"{k:18s} {v.shape}")
