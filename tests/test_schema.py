from hhspend import schema


def test_dim_category_keys_keep_leading_zero():
    d = schema.dim_category()
    assert "01" in set(d["category_key"])
    assert d.loc[d.category_key == "overall", "level"].item() == "Total"
    assert d["is_essential"].sum() == 4


def test_dim_date_key_format_and_survey_flag():
    d = schema.dim_date("2019-01-01", "2019-03-01")
    assert d["date_key"].tolist() == [20190101, 20190201, 20190301]
    assert d["is_survey_year"].all()


def test_fact_expenditure_is_decile_grain():
    f = schema.fact_expenditure()
    assert len(f) == 13 * 10
    assert set(f["income_group"]) == {"B40", "M40", "T20"}
