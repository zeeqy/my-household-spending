"""Turn raw OpenDOSM files into tidy tables in data/processed/.

Tidy = one row per observation, one column per variable, years as integers,
CPI division codes mapped to names.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from hhspend.fetch import ROOT, fetch

PROCESSED = ROOT / "data" / "processed"
MANUAL = ROOT / "data" / "manual"

# MCOICOP 2-digit divisions (names from the data.gov.my catalogue translations)
DIVISIONS: dict[str, str] = {
    "01": "Food & Beverages",
    "02": "Alcohol & Tobacco",
    "03": "Clothing & Footwear",
    "04": "Housing & Utilities",
    "05": "Furnishings & Household",
    "06": "Health",
    "07": "Transport",
    "08": "Information & Communication",
    "09": "Recreation & Culture",
    "10": "Education",
    "11": "Restaurants & Accommodation",
    "12": "Insurance & Financial",
    "13": "Personal Care & Misc",
    "overall": "Overall",
}

# Essentials vs discretionary, used for the "essentials share" metric
ESSENTIAL = {"01", "04", "06", "07"}

REGION: dict[str, str] = {
    "Johor": "Southern",
    "Melaka": "Southern",
    "Negeri Sembilan": "Southern",
    "Kedah": "Northern",
    "Perlis": "Northern",
    "Pulau Pinang": "Northern",
    "Perak": "Northern",
    "Kelantan": "East Coast",
    "Terengganu": "East Coast",
    "Pahang": "East Coast",
    "Selangor": "Central",
    "W.P. Kuala Lumpur": "Central",
    "W.P. Putrajaya": "Central",
    "Sabah": "East Malaysia",
    "Sarawak": "East Malaysia",
    "W.P. Labuan": "East Malaysia",
}

# National income deciles -> income groups (DOSM definition: B40 = bottom 4 deciles)
DECILE_GROUP = {
    f"d{i:02d}": ("B40" if i <= 4 else "M40" if i <= 8 else "T20") for i in range(1, 11)
}

# Survey years used for real-income comparison (2020 was a COVID special estimate; excluded)
INCOME_YEARS = [2016, 2019, 2022, 2024]


def _year(s: pd.Series) -> pd.Series:
    return pd.to_datetime(s).dt.year.astype(int)


def income_state() -> pd.DataFrame:
    df = fetch("hh_income_state")
    nat = fetch("hh_income").assign(state="Malaysia")
    df = pd.concat([df, nat], ignore_index=True)
    df["year"] = _year(df["date"])
    df = df[df["year"].isin(INCOME_YEARS)]
    return df[["state", "year", "income_mean", "income_median"]].sort_values(["state", "year"])


def cpi_state_annual() -> pd.DataFrame:
    """Annual-average CPI (2010=100) by state and division, plus 'Malaysia' from headline."""
    st = fetch("cpi_state")
    nat = fetch("cpi_headline").assign(state="Malaysia")
    df = pd.concat([st, nat], ignore_index=True)
    df["year"] = _year(df["date"])
    # only full years, so the annual average is not biased by a partial year
    counts = df.groupby(["state", "division", "year"])["index"].transform("size")
    df = df[counts == 12]
    out = df.groupby(["state", "division", "year"], as_index=False)["index"].mean()
    out["index"] = out["index"].round(2)
    out["division_name"] = out["division"].map(DIVISIONS)
    return out


def cpi_monthly() -> pd.DataFrame:
    """National monthly CPI by division for all households vs low-income households."""
    hl = fetch("cpi_headline").assign(basket="All households")
    lo = fetch("cpi_lowincome").assign(basket="Low-income (<RM3k)")
    df = pd.concat([hl, lo], ignore_index=True)
    df["date"] = pd.to_datetime(df["date"])
    df = df[df["date"] >= "2010-01-01"]
    df["division_name"] = df["division"].map(DIVISIONS)
    return df[["date", "basket", "division", "division_name", "index"]]


def expenditure_by_group() -> pd.DataFrame:
    """HES 2024 Table 3.14 (RM/month by national income decile) -> B40/M40/T20.

    Deciles hold equal numbers of households, so a group's mean is the simple
    mean of its decile means.
    """
    raw = pd.read_csv(MANUAL / "hes2024_expenditure_by_decile.csv", dtype={"division": str})
    long = raw.melt(id_vars="division", value_vars=list(DECILE_GROUP), var_name="decile")
    long["income_group"] = long["decile"].map(DECILE_GROUP)
    grp = long.groupby(["income_group", "division"], as_index=False)["value"].mean()
    grp = grp.rename(columns={"value": "rm_per_month"})
    grp = grp[grp["division"] != "overall"]
    grp["share"] = grp["rm_per_month"] / grp.groupby("income_group")["rm_per_month"].transform(
        "sum"
    )
    grp["division_name"] = grp["division"].map(DIVISIONS)
    grp["year"] = 2024
    return grp[["year", "income_group", "division", "division_name", "rm_per_month", "share"]]


# District names spelled differently between HIES 2022 and 2024 -> one canonical name
DISTRICT_ALIASES: dict[tuple[str, str], str] = {
    ("Perak", "Larut & Matang"): "Larut Dan Matang",
    ("Pulau Pinang", "S.P. Selatan"): "Seberang Perai Selatan",
    ("Pulau Pinang", "S.P.Tengah"): "Seberang Perai Tengah",
    ("Pulau Pinang", "S.P.Utara"): "Seberang Perai Utara",
    ("Sarawak", "Lubok antu"): "Lubok Antu",
    ("Terengganu", "Hulu"): "Hulu Terengganu",
}


def harmonise_districts(df: pd.DataFrame) -> pd.DataFrame:
    keys = list(zip(df["state"], df["district"], strict=True))
    df = df.copy()
    df["district"] = [DISTRICT_ALIASES.get(k, k[1]) for k in keys]
    return df


def district() -> pd.DataFrame:
    df = harmonise_districts(fetch("hies_district"))
    df["year"] = _year(df["date"])
    return df.drop(columns="date")


def state_profile() -> pd.DataFrame:
    """One row per state: region, population, households, internet access (latest years)."""
    pop = fetch("population_state")
    pop = pop[(pop.sex == "both") & (pop.age == "overall") & (pop.ethnicity == "overall")]
    pop = pop.assign(year=_year(pop["date"]))
    pop = pop[pop["year"] == 2024][["state", "population"]]
    pop["population"] = (pop["population"] * 1000).round().astype(int)  # source is '000

    hh = fetch("hh_profile_state").assign(year=lambda d: _year(d["date"]))
    hh = hh[hh["year"] == 2024][["state", "households"]]

    net = fetch("hh_access_internet").assign(year=lambda d: _year(d["date"]))
    net = net[(net.strata == "overall") & (net.state != "Malaysia")]
    net = net[net["year"] == net["year"].max()][["state", "proportion"]]
    net = net.rename(columns={"proportion": "internet_access_pct"})

    out = pop.merge(hh, on="state").merge(net, on="state")
    out["region"] = out["state"].map(REGION)
    return out[["state", "region", "population", "households", "internet_access_pct"]]


def build_all(out_dir: Path = PROCESSED) -> dict[str, pd.DataFrame]:
    out_dir.mkdir(parents=True, exist_ok=True)
    tables = {
        "income_state": income_state(),
        "cpi_state_annual": cpi_state_annual(),
        "cpi_monthly": cpi_monthly(),
        "expenditure_by_group": expenditure_by_group(),
        "district": district(),
        "state_profile": state_profile(),
    }
    for name, df in tables.items():
        df.to_csv(out_dir / f"{name}.csv", index=False, lineterminator="\n")
    return tables


if __name__ == "__main__":
    for k, v in build_all().items():
        print(k, v.shape)
