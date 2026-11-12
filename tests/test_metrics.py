import pandas as pd
import pytest

from hhspend import metrics as m


def _cpi(rows):
    return pd.DataFrame(rows, columns=["state", "year", "index"]).assign(division="overall")


def test_real_income_uses_state_cpi_and_base_year():
    income = pd.DataFrame(
        {
            "state": ["A", "A"],
            "year": [2019, 2024],
            "income_mean": [1000, 1200],
            "income_median": [800, 1000],
        }
    )
    cpi = _cpi([("A", 2019, 100.0), ("A", 2024, 125.0)])
    out = m.real_income(income, cpi, base_year=2024).set_index("year")
    # 2019 median in 2024 prices = 800 * 125/100
    assert out.loc[2019, "real_income_median"] == 1000
    assert out.loc[2024, "real_income_median"] == 1000  # base year unchanged


def test_real_income_raises_on_missing_cpi():
    income = pd.DataFrame(
        {"state": ["A"], "year": [2019], "income_mean": [1], "income_median": [1]}
    )
    with pytest.raises(ValueError, match="No CPI"):
        m.real_income(income, _cpi([("A", 2024, 100.0)]), base_year=2024)


def test_growth_and_cagr():
    df = pd.DataFrame({"state": ["A", "A"], "year": [2020, 2022], "v": [100.0, 121.0]})
    g = m.growth(df, "v", 2020, 2022).iloc[0]
    assert g["growth_pct"] == pytest.approx(21.0)
    assert g["cagr_pct"] == pytest.approx(10.0)


def _exp():
    return pd.DataFrame(
        {
            "income_group": ["B40", "B40", "T20", "T20"],
            "division": ["01", "12", "01", "12"],
            "division_name": ["Food", "Fin", "Food", "Fin"],
            "rm_per_month": [80.0, 20.0, 50.0, 50.0],
            "share": [0.8, 0.2, 0.5, 0.5],
        }
    )


def test_share_gap_in_percentage_points():
    gap = m.share_gap(_exp()).set_index("division")
    assert gap.loc["01", "gap_pp"] == pytest.approx(30.0)
    assert gap.loc["12", "gap_pp"] == pytest.approx(-30.0)


def test_inflation_pain_weights_price_change_by_wallet_share():
    dates = pd.to_datetime(["2019-01-01", "2020-01-01"])
    rows = []
    for basket in ["All households", "Low-income (<RM3k)"]:
        for div, name, a, b in [
            ("01", "Food", 100, 110),
            ("12", "Fin", 100, 150),
            ("overall", "Overall", 100, 120),
        ]:
            rows += [(dates[0], basket, div, name, a), (dates[1], basket, div, name, b)]
    cpi = pd.DataFrame(rows, columns=["date", "basket", "division", "division_name", "index"])
    pain = m.inflation_pain(cpi, _exp(), start="2019-01-01").set_index("division")
    # food: 0.8 * 10% = 8pp ; fin: 0.2 * 50% = 10pp
    assert pain.loc["01", "contribution_pp"] == pytest.approx(8.0)
    assert pain.loc["12", "contribution_pp"] == pytest.approx(10.0)
    assert pain["pct_of_increase"].sum() == pytest.approx(100.0)
    assert "overall" not in pain.index


def test_minmax():
    s = pd.Series([2.0, 4.0, 6.0])
    assert m.minmax(s).tolist() == [0.0, 0.5, 1.0]
    assert m.minmax(s, invert=True).tolist() == [1.0, 0.5, 0.0]
    assert m.minmax(pd.Series([3.0, 3.0])).tolist() == [0.0, 0.0]


def _districts():
    rows = []
    for name, inc22, inc24, pov in [
        ("Poor", 2000, 2000, 40.0),
        ("Mid", 4000, 4400, 10.0),
        ("Rich", 9000, 10800, 1.0),
    ]:
        rows.append(("S", name, 2022, inc22, pov, 0.3, 1))
        rows.append(("S", name, 2024, inc24, pov, 0.3, 1))
    rows.append(("S", "NewIn2024", 2024, 3000, 20.0, 0.3, 1))
    return pd.DataFrame(
        rows,
        columns=[
            "state",
            "district",
            "year",
            "income_median",
            "poverty",
            "gini",
            "expenditure_mean",
        ],
    )


def test_opportunity_score_ranks_poor_stagnant_district_first():
    s = m.opportunity_score(_districts())
    assert s.iloc[0]["district"] == "Poor"
    assert s.iloc[0]["score"] == pytest.approx(1.0)
    assert s.iloc[-1]["district"] == "Rich"
    assert "NewIn2024" not in set(s["district"])  # no 2022 baseline -> excluded


def test_opportunity_score_rejects_bad_weights():
    with pytest.raises(ValueError):
        m.opportunity_score(
            _districts(), {"low_income": 0.5, "poverty": 0.2, "income_stagnation": 0.2}
        )
