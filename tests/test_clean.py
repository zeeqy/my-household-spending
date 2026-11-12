import pandas as pd
import pytest

from hhspend import clean


def test_decile_groups_follow_dosm_definition():
    groups = pd.Series(clean.DECILE_GROUP).value_counts()
    assert groups.to_dict() == {"B40": 4, "M40": 4, "T20": 2}
    assert clean.DECILE_GROUP["d04"] == "B40" and clean.DECILE_GROUP["d09"] == "T20"


def test_manual_hes_table_rows_sum_to_published_totals():
    t = pd.read_csv(clean.MANUAL / "hes2024_expenditure_by_decile.csv", dtype={"division": str})
    t = t.set_index("division")
    diff = t.drop("overall").sum() - t.loc["overall"]
    assert diff.abs().max() <= 2  # published cells are rounded individually
    assert len(t) == 14


def test_expenditure_by_group_shares_sum_to_one():
    e = clean.expenditure_by_group()
    assert set(e["income_group"]) == {"B40", "M40", "T20"}
    sums = e.groupby("income_group")["share"].sum()
    assert sums.to_numpy() == pytest.approx([1.0, 1.0, 1.0])
    # B40 mean = mean of deciles 1-4 published totals (2186, 2989, 3554, 4119)
    b40 = e[e.income_group == "B40"]["rm_per_month"].sum()
    assert b40 == pytest.approx((2186 + 2989 + 3554 + 4119) / 4, abs=2)


def test_harmonise_districts_maps_2024_spellings():
    df = pd.DataFrame(
        {
            "state": ["Pulau Pinang", "Terengganu", "Johor"],
            "district": ["S.P.Utara", "Hulu", "Hulu"],
        }
    )
    out = clean.harmonise_districts(df)["district"].tolist()
    assert out == ["Seberang Perai Utara", "Hulu Terengganu", "Hulu"]  # state-aware


def test_every_division_has_a_name_and_region_covers_16_states():
    assert len(clean.DIVISIONS) == 14
    assert len(clean.REGION) == 16
