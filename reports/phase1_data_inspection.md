# Phase 1 — Data Acquisition & Raw Inspection

**Date:** 2026-11-20  
**Scope:** 2021-01-01 to 2025-12-31 monthly model window  
**Status:** Phase 1 gate — raw data obtained, schemas recorded, CPI path decided

---

## 1. Raw file inventory

| File | Rows | Columns | Frequency | Date field / format | Source |
|---|---:|---|---|---|---|
| `data/raw/policy_rate.csv` | 132 | 5 | Per MPC meeting | `effective_date` / `YYYY-MM-DD` | StatsGH API (`policy-rate`), original Bank of Ghana |
| `data/raw/usd_ghs_bog.csv` | 1,458 | 6 | Business days | `date` / `YYYY-MM-DD` | Bank of Ghana historical interbank FX table |
| `data/raw/cpi_monthly_statsgh_tracker.csv` | 318 | 6 | Monthly | `period` / `YYYY-MM-01` | StatsGH CPI tracker, original IMF CPI / GSS |
| `data/raw/cpi_inflation_annual.csv` | 113 | 7 | Annual | `period` / `YYYY-12-31` | StatsGH API (`cpi-inflation-annual`), World Bank WDI / IMF WEO |
| `data/raw/cpi_inflation_monthly_api.csv` | 0 | 6 | Monthly | `period` | StatsGH API (`cpi-inflation-monthly`) — **empty** |
| `data/raw/bog_usdghs_historical.json` | 1,458 records | — | Business days | `dd Mon YYYY` in source | Raw BoG AJAX response |
| `data/raw/statsgh_cpi_tracker.html` | — | — | Monthly series page | Embedded series | StatsGH CPI tracker evidence |

Supporting evidence files: `data/raw/bog_historical_fx_page.html` (BoG table page + nonce), `reports/request_log.csv` (every request, status, row count).

---

## 2. Schema details

### 2.1 `policy_rate.csv`

Columns: `meeting_no`, `mpc_dates`, `effective_date`, `rate`, `source_url`.

- 132 rows covering 2002-11-21 to 2026-09-24.
- 2021–2025 subset: 30 meetings, 0 missing values.
- `rate` is in percentage points.
- End-of-year rates: 2021 = 14.5, 2022 = 27.0, 2023 = 30.0, 2024 = 27.0, 2025 = 18.0.

### 2.2 `usd_ghs_bog.csv`

Columns: `date`, `currency`, `pair`, `buying`, `selling`, `mid`.

- 1,458 USDGHS business-day rows, 2021-01-04 to 2026-11-19.
- 2021–2025 subset: 1,238 rows, 0 missing values in `mid`.
- `mid` is GHS per USD.
- The BoG date filter returned 2026 rows as well; cleaning must filter to `<= 2025-12-31`.
- Annual mean of `mid` (2021–2025): 5.8064, 8.3109, 11.0213, 14.2012, 12.5023.

### 2.3 `cpi_monthly_statsgh_tracker.csv`

Columns: `series_key`, `period`, `value`, `unit`, `source`, `source_url`.

- 318 rows: 317 `imf_cpi_m` (2000-01 to 2026-09) + 1 `gss_cpi_m` (2026-10).
- 2021–2025 subset (`imf_cpi_m`): 60 monthly rows, 0 missing values, no duplicate months.
- `value` is year-on-year percentage points.
- The official StatsGH `cpi-inflation-monthly` API returned a header-only CSV (0 rows).

### 2.4 `cpi_inflation_annual.csv`

Columns: `series_key`, `period`, `value`, `unit`, `is_projection`, `source`, `source_url`.

- 113 rows; `wb_cpi` (World Bank WDI) and `imf_cpi` (IMF WEO), 1965–2025 plus flagged projections.
- Used for validation only, not modelling.

---

## 3. Validation against reference values

### 3.1 USD/GHS annual average (BoG `mid`)

| Year | Computed | Reference | Difference |
|---|---:|---:|---:|
| 2021 | 5.8064 | 5.81 | -0.0036 |
| 2022 | 8.3109 | 8.27 | +0.0409 |
| 2023 | 11.0213 | 11.02 | +0.0013 |
| 2024 | 14.2012 | 14.18 | +0.0212 |
| 2025 | 12.5023 | 12.56 | -0.0577 |

**Result:** passes; differences are consistent with source/vintage and averaging method (period average vs business-day mean).

### 3.2 Policy rate end-of-year

| Year | Computed | Reference | Status |
|---|---:|---:|---|
| 2021 | 14.50 | 14.50 | pass |
| 2022 | 27.00 | 27.00 | pass |
| 2023 | 30.00 | 30.00 | pass |
| 2024 | 27.00 | 27.00 | pass |
| 2025 | 18.00 | 18.00 | pass |

### 3.3 Monthly CPI (`imf_cpi_m`) annual average

| Year | Computed | Reference (IMF/WB) | Difference |
|---|---:|---:|---:|
| 2021 | 9.96 | 10.0 | -0.04 |
| 2022 | 30.86 | 31.9 | -1.04 |
| 2023 | 39.02 | 39.2 | -0.18 |
| 2024 | 22.92 | 22.9 | +0.02 |
| 2025 | 14.60 | 14.2 | +0.40 |

December values: 12.6 (2021), 52.1 (2022), 23.2 (2023), 23.8 (2024), 5.4 (2025).

**Result:** broadly passes; 2022 and 2025 show vintage/rebasing differences. The 2022 December value differs from the GSS headline often quoted as 54.1% (this series reports 52.1%). Document, do not silently adjust.

---

## 4. Findings and decisions

1. **Monthly CPI endpoint is empty.** `cpi-inflation-monthly` returned 0 rows.  
   **Decision:** use the monthly series embedded in the StatsGH CPI tracker (`imf_cpi_m`, 60 observations for 2021–2025) as the target series. Record the IMF/GSS vintage caveat in the report.

2. **StatsGH FX dataset is too short.** `bog-fx-rates` stores only the latest 20 business days (19 pairs × 20 = 380 rows).  
   **Decision:** use the Bank of Ghana historical interbank FX table (USDGHS `mid`, 1,238 business-day rows for 2021–2025) and aggregate to monthly averages in Phase 2.

3. **CPI discrepancy.** 2022 average 30.86 vs 31.9 and 2025 average 14.60 vs 14.2; Dec 2022 52.1 vs 54.1.  
   **Decision:** retain the series as published; document the discrepancy in the report's data quality section; do not back-adjust.

4. **Policy-rate anomaly.** Two effective dates in September 2025: 2025-09-17 (21.5) and 2025-09-18 (18.0).  
   **Decision:** month-end forward-fill will use 18.0 for September 2025; note the double-dated observation in the cleaning log.

5. **BoG date filter upper bound.** The BoG table returned 2026 rows even with a 2025 end date.  
   **Decision:** enforce the 2021-01-01 to 2025-12-31 window in `clean_features.py`.

6. **Units are consistent.** Policy rate and CPI are percentage points; FX is GHS/USD. No decimal-vs-percentage mixing detected.

7. **Missing values.** None in the modelling fields after selecting the relevant subsets.

8. **Outliers.** Retain them by default (2022–2024 FX volatility and the 2025 disinflation are genuine macro events, not data errors); document the policy in Phase 2.

---

## 5. Phase 1 gate sign-off

- [x] Raw files obtained and non-empty (except the deliberately empty monthly CPI API file, retained as evidence).
- [x] Schemas, date formats, frequencies, and missing-value counts recorded.
- [x] CPI path decided: StatsGH tracker monthly series (Path B alternative; no manual GSS PDF extraction needed).
- [x] Manual spot-checks pass: policy rate exact; FX within small tolerance; CPI broadly consistent with documented vintage differences.
- [x] Request log written to `reports/request_log.csv`.
- [x] Provenance recorded in `reports/data_source_log.md`.
