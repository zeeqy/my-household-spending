# LEARN.md: defend this project in an interview

## 1. What it does (3 sentences)
It takes official DOSM data on household income, spending and prices and answers four business questions. Who got richer after inflation? How do poorer and richer households spend? Which price rises hurt the poor most? Where should a fintech target first? The results come as a Python analysis, a live Streamlit dashboard and a Power BI star schema with a step-by-step build guide.

## 2. Major decisions

| Decision | Chosen | Alternative | Why |
|---|---|---|---|
| Income measure | **Median** household income | Mean | A few very rich households pull the mean up. The median is what a "typical" household earns. |
| Deflator | **Each state's own CPI** | National CPI for all states | Prices rose at different speeds per state. National CPI would misstate real growth for e.g. KL vs Kelantan. |
| Annual CPI | **12-month average, full years only** | December value, or partial years | Survey income covers a whole year. A partial 2026 year would bias the average. |
| Comparison years | **2019 → 2024** (also 2016, 2022) | Include 2020 | 2020 was a special COVID estimate, not a full survey round. |
| B40/T20 spending | **Transcribe HES 2024 Table 3.14** from the PDF + checksum | Use the state expenditure total only, or skip Q2 | No open dataset splits spending by income group. Real data typed in carefully beats no answer. Never invent it. |
| Group means | **Average of decile means** | Weighted by households | Deciles have equal household counts by definition, so a simple average is exact. |
| "Hurt most" | **Wallet share × price change** | Just rank price changes | A 30% rise in something you rarely buy hurts less than 10% on food. |
| Price index for Q3 | DOSM **low-income CPI** | Headline CPI | It's reweighted for households < RM3k, which is closer to the B40 basket. |
| Fintech targeting | **Transparent min-max score + sensitivity test** | Clustering / ML model | 156 rows and no labels: a model would be hard to explain. A scored shortlist is what a business user can challenge. |
| Power BI grain | **fact_expenditure at decile grain** | Pre-aggregated B40/M40/T20 | It keeps detail for the decile tooltip, and the DAX averages it correctly. |
| App data | **Commit processed CSVs** | Download on app start | Faster cold start on Streamlit Cloud, and the app doesn't break if DOSM's server is down. |
| Packaging for app | `sys.path` insert + `app/requirements.txt` | Install package on Cloud | The simplest setup that works on Streamlit Cloud regardless of which dependency file it picks. |

## 3. Concepts you must understand

- **Nominal vs real income.** Real = nominal × CPI(base year) / CPI(that year). It tells you if purchasing power went up. → `src/hhspend/metrics.py` `real_income`
- **CAGR.** (end/start)^(1/years) − 1. Annual growth rate that compounds to the total. Lets you compare periods of different length. → `metrics.growth`
- **B40/M40/T20.** DOSM income groups: bottom 40%, middle 40%, top 20% of households by income. Here built from national deciles 1–4, 5–8, 9–10. → `clean.DECILE_GROUP`
- **CPI and COICOP divisions.** Price index for a fixed basket (2010 = 100), split into 13 spending categories (MCOICOP). → `clean.DIVISIONS`
- **Share of wallet.** Category spend ÷ total spend for a group. → `clean.expenditure_by_group`, DAX `Share of Wallet %`
- **Contribution to inflation.** Σ (share × price change) ≈ the group's personal inflation. Each term shows how much one category added. → `metrics.inflation_pain`
- **Min-max scaling.** (x − min)/(max − min) maps a signal to 0..1 so signals with different units can be averaged. Inverted when low = good. → `metrics.minmax`
- **Star schema.** Facts (numbers at one grain) surrounded by dimensions (who/when/what). One-to-many, single-direction relationships. → `src/hhspend/schema.py`
- **Context transition (DAX).** CALCULATE inside a row context turns the current row into filters. That's why `Real Median Income` uses FILTER(ALL()). → `powerbi/DAX_MEASURES.md`
- **Row-level security.** A DAX filter on a dimension that limits which rows a user sees. It only flows through relationships. → `powerbi/BUILD_GUIDE.md` step 4
- **Data harmonisation.** The same district was spelled differently in 2022 and 2024. Without a mapping, joins silently drop rows. → `clean.DISTRICT_ALIASES`

## 4. Interview questions (with honest answers)

1. **Why did KL's real income fall when KL is the richest area?**
   Its nominal median rose only 2.4% from 2019 to 2024 while KL prices rose more. Rich in level, but it lost purchasing power. One possible reason is that KL's high-income service jobs recovered slowly after COVID, but I didn't test that.
2. **How do you know your hand-typed table is right?**
   The 13 category rows must add up to the published total for each decile. All are within ±RM2, which is rounding in the source. The mean of the 10 deciles also matches the published overall column within RM1. A test enforces this.
3. **Why use the low-income CPI and not headline?**
   It's DOSM's CPI reweighted for households earning under RM3,000, so it's closer to how the B40 actually spend. Overall it rose slightly *less* than headline, and I report that, but eating out rose faster.
4. **Isn't B40 defined by state, not nationally?**
   DOSM publishes both. The HES table uses national deciles, so "B40" in Q2/Q3 means the national bottom 40%. A B40 household in KL earns more than one in Kelantan, and the national split hides that.
5. **How sensitive is your fintech ranking to the weights?**
   I tested equal, income-heavy and poverty-heavy weights. 15–19 of the default top 20 stay in, and 17–18 are always in Sabah or Sarawak. The order changes, the conclusion doesn't.
6. **What would you add with more time or data?**
   E-wallet or bank-account penetration per district (BNM or industry data), the number of households per district for market size, and branch/ATM density.
7. **Why not use machine learning for Q4?**
   There's no target variable (no data on actual fintech uptake) and only 156 rows. An unsupervised cluster would be harder to explain and no more valid. A transparent score that a product manager can re-weight is more useful.
8. **Why is `category_key` text in Power BI?**
   Codes like "01" lose the leading zero as numbers, and the "overall" key is text anyway. A wrong type breaks the relationship silently.
9. **Why does your RLS not hide the spending page?**
   `fact_expenditure` is national and not related to `dim_state`. RLS only filters through relationships. I'd document that, or exclude that page for state roles.
10. **What did you learn about the data that surprised you?**
    Three things. KL and Putrajaya going backwards in real terms. Insurance & financial services being the biggest spending gap in T20's favour. And district names changing spelling between survey rounds.

## 5. What is weak, and how to say it
- **Aggregates only.** *"I worked with published medians, not household microdata, so I can't put confidence intervals on the differences. Small changes like Perlis −0.2% are effectively flat."*
- **National spending split.** *"Spending by income group is only published nationally, so I assume the B40 basket looks similar across states. That's a real limitation for Sabah."*
- **Manual transcription.** *"One table came from a PDF. I typed it in and validated it with a checksum test rather than leaving the question unanswered."*
- **Heuristic score.** *"The opportunity score is a screening tool with judgement weights, not a demand model. I showed it's robust to the weights, but it ignores market size."*
- **Mixed timeframes.** *"Spending shares are from 2024 but price changes run to Sep 2026. I use them to rank which categories matter, not to compute a ringgit amount."*

## 6. Resume bullets
- **[data]** Analysed 10 official DOSM datasets (household income, 50k+ monthly CPI records, 156 districts) in Python to show that KL's real median household income fell 5.2% from 2019 to 2024 while the national median rose 9.3%.
- **[data / BI]** Designed a Power BI star schema (4 facts, 4 dimensions), 30+ DAX measures and row-level security by state, and published a Streamlit dashboard answering 4 cost-of-living questions for Malaysian households.
- **[data / fintech]** Built a transparent district scoring model for fintech go-to-market. It ranked 156 districts, put 18 of the top 20 in Sabah and Sarawak, and held up under 3 alternative weightings.
- **[SWE]** Built a tested Python pipeline (uv, pytest with 16 tests, ruff, GitHub Actions) that caches source data, catches district names that changed between survey years, and checksums a hand-transcribed report table.

## Power BI practice log (fill in as you build)
| Page | PL-300 skill practised | What was hard |
|---|---|---|
| Model | relationships, data types, hiding keys | |
| Q1 | parameters, CALCULATE, conditional formatting | |
| Q2 | report-page tooltip | |
| Q3 | Analyze/explain, forecast, visual calculations | |
| Q4 | drill-through, bookmarks, RANKX/ALLSELECTED | |
| RLS | static + dynamic roles | |
