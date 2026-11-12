# Data sources

All data is official, published by the Department of Statistics Malaysia (DOSM) through OpenDOSM / data.gov.my.
Licence: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (data.gov.my open data terms).
Raw files are cached in `data/raw/` (gitignored) by `src/hhspend/fetch.py`; rerun it to refresh.

| Dataset (catalogue id) | What it gives | Download URL | Retrieved |
|---|---|---|---|
| `hh_income_state` | Mean/median household gross income by state, 1970–2024 | https://storage.dosm.gov.my/hies/hh_income_state.parquet | 2026-11-12 |
| `hh_income` | Same, national | https://storage.dosm.gov.my/hies/hh_income.parquet | 2026-11-12 |
| `hies_state` | Income, expenditure, Gini, poverty by state, 2022 & 2024 | https://storage.dosm.gov.my/hies/hies_state.parquet | 2026-11-12 |
| `hies_district` | Same, by district (160 districts), 2022 & 2024 | https://storage.dosm.gov.my/hies/hies_district.parquet | 2026-11-12 |
| `hies_state_percentile` | Income percentile cut-offs by state (B40/M40/T20 thresholds) | https://storage.dosm.gov.my/hies/hies_state_percentile.parquet | 2026-11-12 |
| `cpi_state` | Monthly CPI by state × 13 MCOICOP divisions, 2010–2026 | https://storage.dosm.gov.my/cpi/cpi_2d_state.parquet | 2026-11-12 |
| `cpi_headline` | Monthly national CPI × division | https://storage.dosm.gov.my/cpi/cpi_2d.parquet | 2026-11-12 |
| `cpi_lowincome` | Monthly CPI reweighted for households earning < RM3,000 | https://storage.dosm.gov.my/cpi/cpi_2d_lowincome.parquet | 2026-11-12 |
| `population_state` | Population by state (thousands) | https://storage.dosm.gov.my/population/population_state.parquet | 2026-11-12 |
| `hh_profile_state` | Number of households by state | https://storage.dosm.gov.my/demography/hh_lq_state.parquet | 2026-11-12 |
| `hh_access_internet` | % households with internet access by state | https://storage.dosm.gov.my/icths/hh_access_internet.parquet | 2026-11-12 |

Catalogue pages: `https://data.gov.my/data-catalogue/<id>`. Division names come from the MCOICOP lookup (`https://storage.dosm.gov.my/dictionaries/mcoicop.parquet`).

## Manually transcribed table

**`data/manual/hes2024_expenditure_by_decile.csv`**: spending by category split by income group is **not** published as an open dataset, only in the PDF report.

- Source: DOSM, *Household Expenditure Survey Report, Malaysia 2024*, **Table 3.14** "Mean monthly household consumption expenditure by decile income groups, Malaysia, 2024" (RM), printed page 127 (PDF page 143).
- PDF: https://storage.dosm.gov.my/hies/household_expenditure_2024.pdf (retrieved 2026-11-12).
- Scope: Malaysian citizen households, national income deciles, 13 MCOICOP divisions.
- Transcribed by hand from the PDF text layer. Check: the division rows sum to the published decile totals within ±2 RM (rounding in the source), and the mean of the 10 deciles matches the published total column within RM1.
- B40 = deciles 1–4, M40 = 5–8, T20 = 9–10 (DOSM definition). Deciles have equal household counts, so a group mean is the simple mean of its decile means.
