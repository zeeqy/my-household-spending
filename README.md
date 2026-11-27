# Malaysian household income, spending & inflation

**Who got richer, who fell behind, what is squeezing the B40, and where a fintech should look first. Built on official DOSM data.**

[![ci](https://github.com/zeeqy/my-household-spending/actions/workflows/ci.yml/badge.svg)](https://github.com/zeeqy/my-household-spending/actions) · **Live dashboard:** [my-household-spending.streamlit.app](https://my-household-spending.streamlit.app) · Power BI report: _screenshots coming (built from [`powerbi/BUILD_GUIDE.md`](powerbi/BUILD_GUIDE.md))_

![Streamlit dashboard, fintech opportunity tab](docs/app_q4.jpg)

## The problem
"Average household income went up" says little about who can afford what. A bank, an e-wallet or a policy team needs answers to four questions:

1. Which states saw **real** (inflation-adjusted) income growth, and which went backwards?
2. How does the **spending mix** of B40 households differ from T20?
3. Which **price rises** hurt lower-income households most?
4. Where would a **fintech** (e-wallet, BNPL, micro-savings) find the most underserved users?

## Data
All official, from the Department of Statistics Malaysia via [OpenDOSM / data.gov.my](https://open.dosm.gov.my) (CC BY 4.0). Full list with URLs and retrieval dates: [`data/SOURCES.md`](data/SOURCES.md).

- Household Income Survey: by state 2016–2024, by district (156 districts) 2022 & 2024
- CPI by state × 13 categories, monthly 2010 – Sep 2026, plus DOSM's **low-income CPI** (households < RM3,000)
- Population, households, internet access by state
- **HES 2024 Table 3.14** (spending by category × income decile). It exists only as a PDF table, so I transcribed it by hand and checksummed it against the published totals.

## Key findings

| # | Finding |
|---|---|
| Q1 | Malaysia's real median household income rose **+9.3%** from 2019 to 2024 (about 1.8% a year). **Kuala Lumpur (−5.2%) and Putrajaya (−7.5%) went backwards**, and Perlis was flat. Since 2022 the poorer states caught up fastest: Kelantan +10%, Terengganu +9%. |
| Q2 | Essentials take **60% of B40 spending vs 49% for T20**. B40 spend **twice the share on food at home** (22% vs 11%) and only **2.3% on insurance & financial services** (T20: 6.6%), the biggest gap in T20's favour. |
| Q3 | The low-income CPI rose 12.9% since Jan 2019, slightly *less* than headline (14.2%). But **eating out (+27% for the low-income basket vs +23% overall), food and housing caused ~78% of the B40 cost-of-living rise**. |
| Q4 | Screening 156 districts on low income, poverty and income stagnation: **18 of the top 20 are in Sabah and Sarawak** (Kalabakan, Pitas, Kota Marudu top). This holds under every weighting tested. Those states also have the lowest internet access (~92%), so plan for **low-bandwidth e-wallet + micro-savings with agent cash-in**. **BNPL is the risky one** for households spending 60% on essentials. |

<p>
<img src="reports/figures/q1_real_income_2019_2024.png" width="49%" alt="Real median household income growth by state, 2019 to 2024">
<img src="reports/figures/q3_inflation_pain.png" width="49%" alt="Contribution of each category to the B40 cost-of-living increase">
</p>

The full story with method notes is in [`notebooks/02_analysis.ipynb`](notebooks/02_analysis.ipynb).

## Stack
Python 3.12 · uv · pandas · Plotly · Streamlit · Power BI (star schema + DAX) · pytest · ruff · GitHub Actions

## Architecture

```mermaid
flowchart LR
    A[OpenDOSM parquet<br/>storage.dosm.gov.my] -->|fetch.py<br/>cached| B[data/raw]
    P[HES 2024 PDF<br/>Table 3.14] -->|hand transcription<br/>+ checksum| M[data/manual]
    B --> C[clean.py<br/>tidy tables]
    M --> C
    C --> D[data/processed/*.csv]
    D --> E[metrics.py<br/>real income, share of wallet,<br/>inflation pain, opportunity score]
    E --> N[notebooks<br/>01_clean, 02_analysis]
    E --> S[Streamlit app]
    C --> X[schema.py] --> PB[powerbi/csv<br/>star schema] --> R[Power BI report<br/>DAX + RLS]
```

Power BI model: `fact_income`, `fact_district`, `fact_expenditure`, `fact_cpi` around `dim_state`, `dim_date`, `dim_category`, `dim_income_group`. See [`powerbi/DAX_MEASURES.md`](powerbi/DAX_MEASURES.md).

## How to run

```bash
uv sync --group dev
```
```bash
uv run python -m hhspend.clean
```
```bash
uv run python -m hhspend.schema
```
```bash
uv run streamlit run app/streamlit_app.py
```
```bash
uv run pytest
```

The first command installs everything. `clean` downloads the data (cached) and builds the tidy tables. `schema` exports the Power BI CSVs. No API keys needed (`.env.example` is only an optional URL override). `data/processed/` is committed, so the app runs without downloading anything.

## Repo map
```
src/hhspend/   fetch · clean · metrics · charts · schema
notebooks/     01_clean (checks)  02_analysis (Q1–Q4 story)
app/           Streamlit dashboard
powerbi/       csv/ star schema · DAX_MEASURES.md · BUILD_GUIDE.md (PL-300 practice)
data/          SOURCES.md · manual/ (HES 2024 table) · processed/
tests/         metrics, cleaning, schema
```

## Limitations
- **Aggregates, not microdata.** HIES gives published medians, so there are no confidence intervals or significance tests.
- **Spending by income group is national only** (HES 2024). B40 in Sabah may spend differently from B40 in Selangor.
- **The low-income CPI is national.** Real income per state uses each state's all-household CPI.
- **The opportunity score is a screening heuristic** with judgement-based weights (tested for sensitivity). It has no market-size term, and e-wallet or bank penetration data isn't in OpenDOSM.
- **One table was transcribed by hand** from a PDF. It is checked against the published totals (±RM2 rounding), but it is still a manual step.
