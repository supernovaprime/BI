# Phase 2 — Cleaning & Feature Engineering Report

**Date:** 2026-11-20  
**Inputs:** `data/raw/policy_rate.csv`, `data/raw/usd_ghs_bog.csv`, `data/raw/cpi_monthly_statsgh_tracker.csv`  
**Output:** `data/processed/cleaned_data.csv`  
**Script:** `src/clean_features.py`  
**Status:** Phase 2 gate — passed (57 rows, 0 missing modelling values)

---

## 1. Monthly alignment decisions

### 1.1 Exchange rate (daily → monthly average)

- Source: BoG USDGHS `mid` rate, 1,238 business-day observations (2021-01-04 to 2025-12-31 after filtering; raw file also contains 2026, which is excluded).
- Aggregation: arithmetic mean of daily `mid` within each calendar month.
- Rationale: monthly averages smooth daily noise and are the most defensible aggregation for macro analysis; month-end values would be more sensitive to a single trading day.
- Result: 60 monthly FX values, no missing months.
- Validation: annual means (5.8064, 8.3109, 11.0213, 14.2012, 12.5023) closely match the reference values (5.81, 8.27, 11.02, 14.18, 12.56).

### 1.2 Policy rate (event → monthly, month-end last known)

- Source: BoG MPC decisions (`effective_date`, `rate`), all decisions up to 2025-12-31.
- Alignment: for each month, take the most recent rate with `effective_date` on or before the month-end date (backward `merge_asof`). This is a forward-fill of known information, not future information.
- Rationale: the MPC meets roughly six times a year; the rate is constant between meetings. Month-end last-known captures mid-month changes within the month they occur.
- Limitation: the monthly policy rate is an assumption derived from event dates, not an observed monthly series. Documented here and in the decision log.
- Special case: September 2025 has two effective dates — 2025-09-17 (21.5) and 2025-09-18 (18.0). Month-end alignment uses 18.0 for September 2025.
- Result: 60 monthly policy-rate values, no missing months.

### 1.3 Inflation (monthly, target)

- Source: StatsGH CPI tracker, `imf_cpi_m` series (GSS index via IMF), 2021-01 to 2025-12.
- Alignment: monthly period start dates; one row per month.
- Unit: year-on-year percentage points (confirmed: values span 5.4 to 52.1, not 0.054 to 0.521).
- Data-quality caveat: the IMF-vintage series differs slightly from annual IMF/WB figures and from the commonly quoted GSS December 2022 headline (52.1 vs 54.1). Values are retained as published; see `reports/phase1_data_inspection.md` and `reports/data_source_log.md`.

### 1.4 Canonical monthly index

- `pd.date_range("2021-01-01", "2025-12-31", freq="MS")` → 60 month-start rows.
- Merged with one row per month from each series; duplicate-month check passed.

---

## 2. Lag features and anti-leakage choices

| Column | Definition | Why |
|---|---|---|
| `inflation_lag1` | prior month's `inflation_yoy` | inflation is persistent; avoids same-month target leakage |
| `policy_rate_lag1` | prior month's aligned `policy_rate` | charter specifies policy-rate lag-1; avoids using same-month policy decisions |
| `usd_ghs_lag1` | prior month's monthly-average FX | captures one-month pass-through |
| `usd_ghs_lag3` | FX three months prior | captures slower pass-through |

**Model features (`config.FEATURES`):** `policy_rate_lag1`, `usd_ghs_lag1`, `usd_ghs_lag3`, `inflation_lag1`.

**Excluded from features:** current-month `policy_rate` and `usd_ghs` (kept in the dataset for descriptive context only), preventing same-month information leakage.

**Hand-check examples:**
- 2021-04 `inflation_lag1` = 10.3 (2021-03 value) ✓
- 2021-05 `policy_rate_lag1` = 14.5 (2021-04 aligned rate) ✓
- 2021-04 `usd_ghs_lag3` = 5.760768 (2021-01 monthly mean) ✓

Automated checks in `tests/test_clean_features.py` verify all lag rows, not just three.

---

## 3. Missing values and row retention

- Rows before filtering: 60.
- Rows dropped: 3 (2021-01, 2021-02, 2021-03) because `usd_ghs_lag3` requires three prior months.
- Rows retained: 57 (2021-04 to 2025-12).
- Missing values in modelling columns after filtering: 0.
- No non-lag missing values were encountered; the only NaNs were lag-induced.

---

## 4. Outlier policy

- Method: per-column z-scores using population standard deviation.
- Result: no observations with |z| > 3 in any modelling column.
- Decision: retain all observations. Macro outliers in this window (2022–2024 FX volatility, 2025 disinflation) are genuine economic events, not data errors. No exclusion rule applied.
- Documented in the decision log.

---

## 5. Validation results

All checks passed:

| Check | Result |
|---|---|
| Row count 55–58 | 57 |
| Start year 2021 | 2021-04-01 |
| End year 2025 | 2025-12-01 |
| No missing values in modelling columns | 0 |
| Unique months | 0 duplicates |
| Dates sorted | True |
| No month gaps | 0 |
| Inflation range 5–54 | 5.4–52.1 |
| Policy rate range 0–100 | 13.5–30.0 |
| FX positive | 5.7308–15.9889 |
| Reference inflation 2021-12 | 12.6 |
| Reference inflation 2023-12 | 23.2 |
| Reference inflation 2025-12 | 5.4 |

Automated validation: `pytest -q` → 4 passed.

---

## 6. Final schema (`data/processed/cleaned_data.csv`)

Column order:

`date, inflation_yoy, policy_rate, usd_ghs, inflation_lag1, policy_rate_lag1, usd_ghs_lag1, usd_ghs_lag3`

- `date`: month start (`YYYY-MM-01`), sorted ascending, unique.
- `inflation_yoy`: target, percentage points.
- `policy_rate`, `usd_ghs`, lags: features/context as described above.
- No missing values.

---

## 7. Decision log entries

The following are recorded in `reports/decision_log.md`:

- FX monthly aggregation = arithmetic mean of business-day `mid`.
- Policy rate = month-end last-known effective rate; lag-1 used as a model feature.
- Lag set = `inflation_lag1`, `policy_rate_lag1`, `usd_ghs_lag1`, `usd_ghs_lag3`; current-month values excluded from features.
- Dropped 3 lag-induced rows; 57 retained.
- Outliers retained by default; no |z| > 3.

---

## 8. Phase 2 gate sign-off

- [x] `data/processed/cleaned_data.csv` exists with the required columns.
- [x] No missing values in modelling columns.
- [x] Every transformation is reproducible by running `python src/clean_features.py`.
- [x] Validation checks pass and are recorded.
- [x] `pytest -q` passes.
- [x] Decisions documented in `reports/decision_log.md`.
