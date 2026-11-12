# DAX measures

All measures for the `.pbix`. Put them in a dedicated empty table called **`_Measures`** (Enter data → one blank column → delete the column once a measure exists). Use display folders as listed.

Model assumptions (see `BUILD_GUIDE.md` step 2):

```
dim_state[state_key]        1 ─→ * fact_income, fact_district, fact_cpi
dim_date[date_key]          1 ─→ * fact_income, fact_district, fact_cpi, fact_expenditure
dim_category[category_key]  1 ─→ * fact_cpi, fact_expenditure        (Text type! "01" not 1)
dim_income_group[income_group] 1 ─→ * fact_expenditure
```
All single-direction (dimension filters fact). Survey facts sit on `date_key = YYYY0101`.

What-if / field parameters to create first (Modeling → New parameter → Numeric range):

| Parameter | Range | Default | Used by |
|---|---|---|---|
| `Start Year` | 2016–2024, step 1 | 2019 | real income growth |
| `End Year` | 2016–2024, step 1 | 2024 | real income growth |
| `Base Year` | 2016–2024, step 1 | 2024 | real income (prices of which year) |
| `W Income` | 0–1, step 0.05 | 0.4 | opportunity score |
| `W Poverty` | 0–1, step 0.05 | 0.3 | opportunity score |
| `W Stagnation` | 0–1, step 0.05 | 0.3 | opportunity score |

Each creates a table plus a `… Value` measure (e.g. `[Start Year Value]`).

---

## 1 · Income (folder: `Income`)

```dax
Median Income =
AVERAGE ( fact_income[income_median] )
```
One row per state per year, so for a single state-year this is that state's published median. **Across several states it is an unweighted average of medians, which is not the national median.** For national figures, filter `dim_state[is_national] = TRUE` (the Malaysia row holds DOSM's official national number).

```dax
Mean Income =
AVERAGE ( fact_income[income_mean] )
```

```dax
Real Median Income =
-- nominal median re-expressed in [Base Year] prices using the state's own CPI
VAR BaseKey = [Base Year Value] * 10000 + 101
RETURN
    AVERAGEX (
        fact_income,
        VAR s = fact_income[state_key]
        VAR BaseCPI =
            MAXX (
                FILTER ( ALL ( fact_income ),
                    fact_income[state_key] = s && fact_income[date_key] = BaseKey ),
                fact_income[cpi_annual_avg]
            )
        RETURN fact_income[income_median] * DIVIDE ( BaseCPI, fact_income[cpi_annual_avg] )
    )
```
*Why `FILTER(ALL(...))` and not `CALCULATE`:* inside `AVERAGEX` there is a row context. `CALCULATE` would trigger **context transition** and filter on every column of the current row, including its year. Then you could never "see" the base year. A plain `FILTER` over `ALL` avoids that. This is a classic exam trap.

`cpi_annual_avg` was pre-computed in Python (12-month average of the state's overall CPI). See the exercise at the end for a pure-DAX version.

```dax
Real Median (Start) =
VAR y = [Start Year Value]
RETURN CALCULATE ( [Real Median Income], REMOVEFILTERS ( dim_date ), dim_date[year] = y )

Real Median (End) =
VAR y = [End Year Value]
RETURN CALCULATE ( [Real Median Income], REMOVEFILTERS ( dim_date ), dim_date[year] = y )
```
The value is put in a `VAR` first because a CALCULATE filter argument must be a fixed value, not a measure evaluated per row.

```dax
Real Income Growth % =
DIVIDE ( [Real Median (End)], [Real Median (Start)] ) - 1

Real Income CAGR % =
VAR n = [End Year Value] - [Start Year Value]
RETURN IF ( n > 0, ( DIVIDE ( [Real Median (End)], [Real Median (Start)] ) ) ^ ( 1 / n ) - 1 )

Nominal Income Growth % =
VAR ys = [Start Year Value]
VAR ye = [End Year Value]
RETURN
    DIVIDE (
        CALCULATE ( [Median Income], REMOVEFILTERS ( dim_date ), dim_date[year] = ye ),
        CALCULATE ( [Median Income], REMOVEFILTERS ( dim_date ), dim_date[year] = ys )
    ) - 1

Inflation Gap (pp) =
-- how much growth inflation "ate"
[Nominal Income Growth %] - [Real Income Growth %]

Went Backwards =
IF ( [Real Income Growth %] < 0, "Fell in real terms", "Grew in real terms" )

Growth Colour =
-- for conditional formatting (Format → Bars → fx → Field value)
IF ( [Real Income Growth %] < 0, "#eb6834", "#2a78d6" )
```

```dax
Poverty Rate % =
AVERAGE ( fact_income[poverty] ) / 100

Gini =
AVERAGE ( fact_income[gini] )
```
(Only 2022 and 2024 have poverty/Gini at state level. Earlier years are blank by design.)

---

## 2 · Spending (folder: `Spending`)

`fact_expenditure` is at **decile** grain (10 rows per category). Deciles hold equal household counts, so a group's mean spend is the average of its decile means.

```dax
Spend per Household (RM) =
-- mean monthly spend per household for the selected deciles/groups and categories
CALCULATE (
    AVERAGEX (
        VALUES ( fact_expenditure[decile_num] ),
        CALCULATE ( SUM ( fact_expenditure[rm_per_month] ) )
    ),
    REMOVEFILTERS ( dim_date )   -- HES is a single 2024 snapshot; ignore date slicers
)
```

```dax
Share of Wallet % =
DIVIDE (
    [Spend per Household (RM)],
    CALCULATE ( [Spend per Household (RM)], REMOVEFILTERS ( dim_category ) )
)
```

```dax
Share B40 % =
CALCULATE ( [Share of Wallet %], dim_income_group[income_group] = "B40" )

Share T20 % =
CALCULATE ( [Share of Wallet %], dim_income_group[income_group] = "T20" )

Share Gap B40 vs T20 (pp) =
( [Share B40 %] - [Share T20 %] ) * 100

Essentials Share % =
CALCULATE ( [Share of Wallet %], dim_category[is_essential] = TRUE () )

T20 to B40 Spend Ratio =
DIVIDE (
    CALCULATE ( [Spend per Household (RM)], dim_income_group[income_group] = "T20" ),
    CALCULATE ( [Spend per Household (RM)], dim_income_group[income_group] = "B40" )
)
```
Essentials = Food & Beverages, Housing & Utilities, Health, Transport (flag set in `dim_category`).

---

## 3 · Prices (folder: `CPI`)

```dax
CPI Index =
AVERAGE ( fact_cpi[cpi_index] )
```
Always slice by one basket and one state; averaging indexes across states is not meaningful.

```dax
CPI YoY % =
-- same month last year. date_key is YYYYMMDD so minus 10000 = minus one year.
VAR k = MAX ( dim_date[date_key] )
VAR cur = [CPI Index]
VAR prev = CALCULATE ( [CPI Index], REMOVEFILTERS ( dim_date ), dim_date[date_key] = k - 10000 )
RETURN DIVIDE ( cur - prev, prev )
```
*Why not `SAMEPERIODLASTYEAR`?* Time-intelligence functions need a marked date table with contiguous **daily** dates. Our calendar is monthly (CPI grain). See exercise B to do it the "official" way.

```dax
CPI Change since Jan 2019 % =
VAR cur = [CPI Index]
VAR base = CALCULATE ( [CPI Index], REMOVEFILTERS ( dim_date ), dim_date[date_key] = 20190101 )
RETURN DIVIDE ( cur, base ) - 1

Low-income CPI Change % =
CALCULATE (
    [CPI Change since Jan 2019 %],
    fact_cpi[basket] = "Low-income",
    dim_state[is_national] = TRUE ()
)

All-household CPI Change % =
CALCULATE (
    [CPI Change since Jan 2019 %],
    fact_cpi[basket] = "All households",
    dim_state[is_national] = TRUE ()
)

Low-income minus All (pp) =
( [Low-income CPI Change %] - [All-household CPI Change %] ) * 100
```
Put a single-select **month** slicer (or a "latest month" filter) on the page: `MAX(dim_date[date_key])` decides the end point.

```dax
B40 Inflation Contribution (pp) =
-- wallet share × price change, summed over categories
SUMX (
    VALUES ( dim_category[category_key] ),
    [Share B40 %] * [Low-income CPI Change %]
) * 100

B40 % of Cost Increase =
DIVIDE (
    [B40 Inflation Contribution (pp)],
    CALCULATE ( [B40 Inflation Contribution (pp)], REMOVEFILTERS ( dim_category ) )
)
```
The `overall` category has no spending rows, so its `[Share B40 %]` is blank and it drops out automatically.

---

## 4 · Districts (folder: `Opportunity`)

```dax
District Median 2024 =
CALCULATE ( AVERAGE ( fact_district[income_median] ), REMOVEFILTERS ( dim_date ), dim_date[year] = 2024 )

District Median 2022 =
CALCULATE ( AVERAGE ( fact_district[income_median] ), REMOVEFILTERS ( dim_date ), dim_date[year] = 2022 )

District Poverty 2024 =
CALCULATE ( AVERAGE ( fact_district[poverty] ), REMOVEFILTERS ( dim_date ), dim_date[year] = 2024 )

District Income Growth % =
DIVIDE ( [District Median 2024], [District Median 2022] ) - 1
```

Min-max scaling against **all districts currently on the page** (`ALLSELECTED`, so a state slicer rescales within that state). Districts without a 2022 value (new in 2024) are excluded, same as in Python:

```dax
S Low Income =
VAR v = [District Median 2024]
VAR t = FILTER ( ALLSELECTED ( fact_district[state_key], fact_district[district] ),
                  NOT ISBLANK ( [District Income Growth %] ) )
VAR mn = MINX ( t, [District Median 2024] )
VAR mx = MAXX ( t, [District Median 2024] )
RETURN IF ( NOT ISBLANK ( v ), 1 - DIVIDE ( v - mn, mx - mn ) )

S Poverty =
VAR v = [District Poverty 2024]
VAR t = FILTER ( ALLSELECTED ( fact_district[state_key], fact_district[district] ),
                  NOT ISBLANK ( [District Income Growth %] ) )
VAR mn = MINX ( t, [District Poverty 2024] )
VAR mx = MAXX ( t, [District Poverty 2024] )
RETURN IF ( NOT ISBLANK ( v ), DIVIDE ( v - mn, mx - mn ) )

S Stagnation =
VAR v = [District Income Growth %]
VAR t = FILTER ( ALLSELECTED ( fact_district[state_key], fact_district[district] ),
                  NOT ISBLANK ( [District Income Growth %] ) )
VAR mn = MINX ( t, [District Income Growth %] )
VAR mx = MAXX ( t, [District Income Growth %] )
RETURN IF ( NOT ISBLANK ( v ), 1 - DIVIDE ( v - mn, mx - mn ) )

Opportunity Score =
VAR wi = [W Income Value]
VAR wp = [W Poverty Value]
VAR ws = [W Stagnation Value]
VAR tot = wi + wp + ws
RETURN DIVIDE ( wi * [S Low Income] + wp * [S Poverty] + ws * [S Stagnation], tot )

Opportunity Rank =
IF (
    NOT ISBLANK ( [Opportunity Score] ),
    RANKX ( ALLSELECTED ( fact_district[state_key], fact_district[district] ),
            [Opportunity Score], , DESC, Dense )
)
```
Dividing by `tot` means the weight sliders don't have to add up to 1. With default weights and no slicers, the scores match `metrics.opportunity_score` in Python. Use that as your test: Kalabakan ≈ 0.83, rank 1.

---

## 5 · Labels and KPIs (folder: `UX`)

```dax
Selected State =
SELECTEDVALUE ( dim_state[state], "All states" )

Q1 Headline =
"Real median income, " & [Start Year Value] & "→" & [End Year Value] & ": "
    & FORMAT ( [Real Income Growth %], "+0.0%;-0.0%" ) & " in " & [Selected State]

Data As Of =
"CPI to " & FORMAT ( CALCULATE ( MAX ( dim_date[date] ), fact_cpi ), "mmm yyyy" )
```
Use these as dynamic titles: Format → Title → fx → Field value.

---

## Exercises (do these after the report works)

**A · Pure-DAX deflator.** Delete `cpi_annual_avg` from the model and rewrite `Real Median Income` to compute the annual CPI from `fact_cpi`. You must filter `category_key = "overall"`, `basket = "All households"`, the row's state and the row's **year** (via `dim_date[year]`), all without context-transition surprises. Compare your numbers to the original.

**B · Proper date table.** In Power Query, build a daily `dim_calendar` with `List.Dates`, mark it as a date table, relate it by `date` (add a `date` column to the facts). Then rewrite `CPI YoY %` with `SAMEPERIODLASTYEAR`. Explain in one sentence which version you'd ship and why.

**C · Calculation group.** In Tabular Editor / model view, create a calculation group *Time Comparison* with items `Current`, `YoY %` and `Since Jan 2019 %`, applied to `[CPI Index]`.
