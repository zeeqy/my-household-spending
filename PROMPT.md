# 02 Malaysian Household Income & Spending Analysis

Classic data analyst project: real public data, clear business questions, a Power BI dashboard. Doubles as PL-300 practice.
Tracks shown: data analysis, BI, fintech/economics.

## Data (OpenDOSM / data.gov.my)
- Household Income & Expenditure Survey (HIES): income by state/district, B40/M40/T20, expenditure by category.
- CPI by category and state (inflation).
- Population by state for per-capita figures.
Use the official download links or API. Record each dataset URL and date retrieved in `data/SOURCES.md`.

## Business questions
1. Which states saw real (inflation-adjusted) income growth, and which went backwards?
2. How does the spending mix (food, housing, transport, etc.) differ between B40 and T20?
3. Which CPI categories hurt lower-income households most?
4. Where would a fintech (e-wallet, BNPL, micro-savings app) find the most underserved users, based on the data?

## Build
1. `notebooks/01_clean.ipynb`: download, clean, reshape to tidy tables.
2. `notebooks/02_analysis.ipynb`: answer each question with charts + written findings.
3. `powerbi/`: export a star schema as CSVs (fact_income, fact_expenditure, fact_cpi, dim_state, dim_date, dim_category).
4. `powerbi/DAX_MEASURES.md`: every measure needed (real income growth, YoY %, share of wallet, etc.) with explanations.
5. `powerbi/BUILD_GUIDE.md`: step-by-step for me to build the .pbix myself (pages, visuals, slicers, drill-through, RLS demo by state, theme). Treat it as PL-300 practice: name which exam skill each step covers.
6. Streamlit fallback dashboard so there is a live web link too.

Note: you can't build the .pbix. I build it from your guide and add screenshots to the README.
