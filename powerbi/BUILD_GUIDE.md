# Power BI build guide (PL-300 practice)

You build `household_spending.pbix` yourself from `powerbi/csv/`. Each step is tagged with the PL-300 skill area it trains (study guide, skills measured as of April 2026):

| Tag | Skill area | Exam weight |
|---|---|---|
| **[PREP]** | Prepare the data | 25–30% |
| **[MODEL]** | Model the data | 25–30% |
| **[VIZ]** | Visualize and analyze the data | 25–30% |
| **[MANAGE]** | Manage and secure Power BI | 15–20% |

Tools: **Power BI Desktop** (free, Microsoft Store). Steps marked ☁️ need the Power BI service, which needs a work or school account. If you don't have one, do the Desktop part and read the rest.
Time: about 4–6 hours over a few sittings. Save often.

Before you start, regenerate the CSVs so they're current:
```bash
uv run python -m hhspend.clean
```
```bash
uv run python -m hhspend.schema
```

---

## Step 1 · Get and shape the data [PREP]

1.1 **Get data → Text/CSV** for each of the 8 files in `powerbi/csv/`. Choose **Transform Data**, not Load. *Skill: connect to data sources; choose a storage mode (Import here, because the data is small and static).*

1.2 **Parameterise the folder path.** Manage Parameters → New → `CsvFolder` (Text) = your path to `powerbi/csv/`. In each query's *Source* step, replace the hard-coded path with `CsvFolder & "fact_cpi.csv"` (and so on). *Skill: create and modify parameters.* Payoff: you can move the project folder without breaking anything.

1.3 **Set data types deliberately.** This is the step most people get wrong.
- `dim_category[category_key]`, `fact_cpi[category_key]`, `fact_expenditure[category_key]` → **Text**. Power Query will guess Whole Number and turn `"01"` into `1`, which silently breaks the join with `"overall"`.
- `date_key` columns → Whole Number. `dim_date[date]` → Date.
- `is_*` columns → True/False.
- Money columns → Fixed decimal number.

*Skill: resolve data type issues.*

1.4 **Profile.** View → tick *Column quality*, *Column distribution*, *Column profile*, and switch to "profile entire data set" (bottom-left). Check:
- `fact_income[poverty]` has blanks for 2016/2019. That's expected, because state poverty data starts in 2022.
- `dim_state[internet_access_pct]` is blank for the Malaysia row only.

*Skill: evaluate data, including data statistics and column properties.*

1.5 **Rename the steps** in Applied Steps (right-click → Rename) to plain English, e.g. "Typed category key as text". *Skill: shape and transform data.*

1.6 **Reference query exercise:** right-click `fact_district` → Reference → name it `district_names`. Keep `district` + `state_key`, Remove Duplicates → this is a district dimension you *could* use. Then **disable load** on it (right-click → uncheck *Enable load*). *Skill: reference vs duplicate queries; disable load for staging queries.*

1.7 **Close & Apply.**

## Step 2 · Model [MODEL]

2.1 Model view. Delete any relationships Power BI auto-detected, then create these (all **one-to-many, single direction**):

| From (one) | To (many) |
|---|---|
| `dim_state[state_key]` | `fact_income`, `fact_district`, `fact_cpi` |
| `dim_date[date_key]` | `fact_income`, `fact_district`, `fact_cpi`, `fact_expenditure` |
| `dim_category[category_key]` | `fact_cpi`, `fact_expenditure` |
| `dim_income_group[income_group]` | `fact_expenditure` |

*Skill: define relationship cardinality and cross-filter direction.* Be ready to explain why single direction: it avoids ambiguous filter paths, and a star schema never needs both directions.

2.2 Arrange it as a **star**: facts in the middle, dimensions around them. Screenshot this view for the README (`docs/model.png`).

2.3 **Hide** every key column on the fact tables (`*_key`, `decile_num`) and `cpi_annual_avg`. Report authors should only see dimension fields and measures. *Skill: configure table and column properties.*

2.4 **Sort-by-column:**
- `dim_date[month_name]` by `month_num`
- `dim_category[category_name]` by `sort_order`
- `dim_income_group[income_group]` by `sort_order`

*Skill: sort by column.*

2.5 **Data categories:** `dim_state[state]` → *State or Province*. `fact_district[district]` → *County*. This helps map visuals geocode. *Skill: column properties.*

2.6 **Hierarchy** in `dim_date`: Year → Quarter → Month name. In `dim_state`: Region → State. *Skill: create hierarchies.*

2.7 Create the 6 **numeric-range parameters** and all **measures** from `DAX_MEASURES.md`, in a `_Measures` table with display folders. Format each one: % measures as Percentage with 1 decimal; RM measures as Currency with 0 decimals. *Skills: create single aggregation measures; use CALCULATE; implement time intelligence measures (CPI YoY); create calculated tables or columns (parameters).*

2.8 **Sanity checks** (put a card or table on a scratch page, then delete it):
- National real median growth 2019→2024 (Start 2019, End 2024, state = Malaysia) = **+9.3%**
- W.P. Kuala Lumpur = **−5.2%**
- `Share B40 %` for Food & Beverages = **22.0%**; for T20 = **11.1%**
- `Opportunity Score` for Kalabakan ≈ **0.83**, rank 1

If these don't match the notebook, the usual causes are a data type (step 1.3) or a relationship direction. *Skill: validate the model against a known source.*

2.9 **Performance Analyzer** (Optimize ribbon): record a refresh of page 3 and find the slowest visual. Try **View → Optimize → Pause visuals** while you edit slicers. *Skill: improve performance by identifying and removing bottlenecks.* Also note that `fact_cpi` (50k rows) is the biggest table; removing the unused `basket` combinations would shrink it.

## Step 3 · Report pages [VIZ]

Theme first: View → Themes → **Customize current theme**:
- Name `hhspend`
- Colours: 1 `#2A78D6` (B40 / positive), 2 `#1BAF7A` (M40), 3 `#EB6834` (T20 / negative), 4 `#B4B2AB` (neutral)
- Background `#FCFCFB`, text `#0B0B0B`, font Segoe UI

Then save it (Customize → Save → `powerbi/hhspend_theme.json`). *Skill: apply and customize a report theme.*

Canvas: 16:9. Every page has a title text box with one clear sentence (the finding, not the topic), a **Data As Of** card, and the same slicer row at the top.

### Page 1 · Overview
- 4 cards:
  - National real income growth (`Real Income Growth %`, filtered to Malaysia)
  - `T20 to B40 Spend Ratio`
  - `Essentials Share %` for B40
  - `Low-income CPI Change %`
- A short text box with the four headline findings
- **Buttons** to pages 2–5 (Insert → Buttons → Navigator → Page navigator)

*Skill: configure navigation for a report.*

### Page 2 · Q1 Real income by state
- Slicers: `Start Year`, `End Year` parameters (single-select).
- **Clustered bar:** `dim_state[state]` × `Real Income Growth %`. Sort descending. Bars coloured by `Growth Colour` (fx → Field value). Exclude Malaysia with a visual-level filter, then add it back as a **constant line**: Analytics pane → X-axis constant line → fx → national value.
- **Line chart:** `dim_date[year]` × `Real Median Income` for 3–4 selected states. Add a `dim_state` slicer.
- **Filled map:** `dim_state[state]`, colour saturation = `Real Income Growth %`. Use a diverging colour scale with 0 as the midpoint.
- Dynamic title on the bar chart using `Q1 Headline` (Format → Title → fx).

*Skills: select an appropriate visual; configure conditional formatting; use the Analytics pane.*

### Page 3 · Q2 Spending mix
- **100% stacked bar:** `dim_income_group[income_group]` × `Spend per Household (RM)`, legend = `dim_category[category_name]`.
- **Clustered bar:** category × `Share Gap B40 vs T20 (pp)`, sorted, conditional colour positive/negative.
- **Table:** category, `Share B40 %`, `Share T20 %`, gap. Add **data bars** on the gap column.
- **Tooltip page:** create a new page and set Page information → *Allow use as tooltip* (size: Tooltip). On it put a small card with `Spend per Household (RM)` and a bar of the 10 deciles (`fact_expenditure[decile_num]`). On the main bar chart: Format → Tooltip → Type: Report page → that page. Hovering a category then shows the full decile curve.

*Skill: configure custom tooltips (report page tooltips).*

### Page 4 · Q3 Inflation
- Slicer: `dim_date[year_month]` (single select, default latest) and `fact_cpi[basket]`.
- **Line chart:** `dim_date[date]` × `CPI Index`, legend = basket, filtered to the Malaysia row and category = Overall. Then **duplicate** it filtered to Restaurants.
- **Bar:** category × `B40 Inflation Contribution (pp)`, data labels = `B40 % of Cost Increase`.
- **Analyze:** right-click a point on the CPI YoY line → **Analyze → Explain the increase**. Also add a **Forecast** (Analytics pane → Forecast, 12 months, 95% CI) to the overall CPI line. Write one sentence on the page about why that forecast is naive (no drivers, just seasonality and trend).
- **Visual calculation** (newer feature, on the exam since 2025): on a table of month × `CPI Index`, add a visual calculation `MoM = [CPI Index] - PREVIOUS([CPI Index])`.

*Skills: use the Analyze feature; apply forecasting; create visual calculations; identify outliers.*

### Page 5 · Q4 Fintech opportunity
- Slicers:
  - `W Income`, `W Poverty`, `W Stagnation` (show as sliders)
  - `dim_state[region]`
- **Table:** `fact_district[district]`, `dim_state[state]`, `Opportunity Rank`, `Opportunity Score`, `District Median 2024`, `District Poverty 2024`, `District Income Growth %`. Sort by rank. Top N filter = 20 by `Opportunity Score`.
- **Scatter:** X `District Median 2024`, Y `District Poverty 2024`, details = district, colour saturation = `Opportunity Score`. Turn on **Find anomalies** if offered.
- **Drill-through:** create page **District detail** with `fact_district[district]` in the drill-through well. On it: cards for each metric, both years side by side, and a text box. Right-click any district on page 5 → Drill through. Add a **Back** button (it's added automatically; style it).
- **Bookmarks:** create "Default weights" and "Poverty-heavy (0.2/0.6/0.2)" bookmarks that set the slicers. Add 2 buttons that trigger them. This shows the ranking is robust (it's the notebook sensitivity check, made interactive).

*Skills: configure drill-through; create and use bookmarks; use slicers and filters; design for interactivity.*

### Usability polish
- **Edit interactions** (Format → Edit interactions): on page 2, stop the map from cross-filtering the line chart.
- **Sync slicers** (View → Sync slicers): sync the `dim_state` slicer across pages 2 and 5.
- **Mobile layout** (View → Mobile layout) for page 1.
- **Accessibility:**
  - Alt text on every visual (Format → General → Alt text, fx with a measure for dynamic alt text)
  - A logical tab order (View → Selection → Tab order)
  - No information shown by colour alone

*Skills: configure the report for accessibility; mobile layout; sync slicers; edit interactions.*

## Step 4 · Row-level security demo [MANAGE]

Story: a state economic planning office should only see its own state.

4.1 Modeling → **Manage roles** → New role `StateUser_Selangor`. Table `dim_state`, rule:
```dax
[state] = "Selangor"
```
Add a second role `StateUser_Sabah`.

4.2 Modeling → **View as** → `StateUser_Sabah`. Check:
- Pages 2 and 5 now show Sabah only.
- **Page 3 (spending) is unchanged.** `fact_expenditure` has no relationship to `dim_state` (HES 2024 is national), so RLS doesn't touch it. In an interview: *"RLS filters through relationships; tables not connected to the secured dimension are not secured. You must design for that."*
- Page 4 low-income CPI disappears, because it's stored on the Malaysia row. Decide whether that's acceptable. One fix is to add the Malaysia row to the rule: `[state] IN {"Sabah", "Malaysia"}`.

4.3 **Dynamic RLS (stretch):** add a table `user_state` (email, state) via Enter data, relate it to `dim_state`, and use the rule `[email] = USERPRINCIPALNAME()` on `user_state`. Test with View as → Other user. *Skill: implement row-level security roles; dynamic vs static RLS.*

☁️ 4.4 Publish to a workspace. Under Dataset → Security, assign members to roles. Test with "Test as role". *Skill: assign users to roles; configure workspace roles (Admin/Member/Contributor/Viewer). Know which of these can edit and which can only view.*

## Step 5 · Deploy and maintain [MANAGE] ☁️

5.1 Publish to **My workspace**, then create an **App** for the report. Know the difference between sharing a report and publishing an app.

5.2 Scheduled refresh: CSVs on a local disk need an **on-premises data gateway (personal mode)**. Writing down why is good exam prep: the service can't reach your laptop without a gateway. The alternative is to put the CSVs on OneDrive or SharePoint, which needs no gateway.

5.3 Apply a **sensitivity label** (if your tenant has them). This is public data, so *Public* is fine.

5.4 Endorse the semantic model as **Promoted**. *Skill: endorsement; manage datasets.*

## Step 6 · Ship it

- Export screenshots of pages 1–5 and the model view to `docs/` and add them to the README.
- Save the `.pbix` to `powerbi/household_spending.pbix`. It is about 2 MB, so it's fine to commit.
- File → Export → **PDF** for recruiters who won't open Power BI (`docs/report.pdf`).
- Add one line per page to `LEARN.md` saying which PL-300 skill you practised and what was hard.

## Self-check: exam-style questions from this build
1. Why is `category_key` Text and not Whole Number? What breaks if it isn't?
2. `Real Median Income` uses `FILTER(ALL(fact_income), …)` instead of `CALCULATE`. What is context transition and why would it break this measure?
3. Your RLS role hides Selangor's income but Selangor users still see national spending. Why, and is it a bug?
4. When would you use DirectQuery instead of Import for this report? (Answer: you wouldn't. Small, static data. Name one case where you would.)
5. What's the difference between a drill-through page and a report-page tooltip?
6. A slicer on `dim_date[year]` empties the spending page. Which DAX function in `Spend per Household (RM)` prevents that?
