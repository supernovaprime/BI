# Data Source Log

Record provenance for every dataset pulled into `data/raw/`. Keep this current whenever `pull_data.py` is run.

All pulls logged in `reports/request_log.csv` (timestamp, source, URL, HTTP status, rows, note).

---

## Policy rate

- Endpoint suffix: `policy-rate`
- Full URL: `https://www.statsgh.com/api/data/policy-rate?format=csv`
- Accessed: 2026-11-20
- Frequency: Per MPC meeting
- Source institution: Bank of Ghana, via StatsGH
- Licence: CC BY 4.0 (credit StatsGH + Bank of Ghana)
- Local file: `data/raw/policy_rate.csv`
- Rows / columns: 132 / 5 (`meeting_no`, `mpc_dates`, `effective_date`, `rate`, `source_url`)
- Notes: Full history 2002-11-21 to 2026-09-24; 2021–2025 subset has 30 meetings and 0 missing values. End-year rates match the reference table (14.5, 27.0, 30.0, 27.0, 18.0). Two September 2025 effective dates (2025-09-17 rate 21.5; 2025-09-18 rate 18.0) — document in cleaning.

## Interbank exchange rates (USD/GHS) — primary attempt

- Endpoint suffix: `bog-fx-rates`
- Full URL: `https://www.statsgh.com/api/data/bog-fx-rates?format=csv`
- Accessed: 2026-11-20
- Frequency: Daily (business days)
- Source institution: Bank of Ghana, via StatsGH
- Licence: CC BY 4.0
- Local file: not retained (checked only)
- Rows / columns: 380 total = 19 currency pairs × 20 business days (2026-10-23 to 2026-11-19), header `rate_date,pair,buying,selling,mid,source_url`
- Notes: **Insufficient for 2021–2025** — StatsGH stores only the most recent 20 business days. Fallback used (below).

## Interbank exchange rates (USD/GHS) — fallback used

- Source: Bank of Ghana historical interbank FX rates
- Page: `https://www.bog.gov.gh/treasury-and-the-markets/historical-interbank-fx-rates/`
- Data request: `https://www.bog.gov.gh/wp-admin/admin-ajax.php?action=get_wdtable&table_id=40` (POST; wpDataTables server-side)
- Accessed: 2026-11-20
- Frequency: Daily (business days)
- Source institution: Bank of Ghana
- Licence: Bank of Ghana public data (original publisher terms apply; StatsGH CC BY 4.0 applies to StatsGH compilations only)
- Local files: `data/raw/usd_ghs_bog.csv` (parsed), `data/raw/bog_usdghs_historical.json` (raw response), `data/raw/bog_historical_fx_page.html` (page/nonce evidence)
- Rows / columns: 1,458 / 6 (`date`, `currency`, `pair`, `buying`, `selling`, `mid`); USDGHS only; 2021-01-04 to 2026-11-19
- 2021–2025 subset: 1,238 business-day rows, 0 missing `mid` values
- Notes: The BoG date filter returned 2026 rows as well; `clean_features.py` must enforce `2021-01-01 <= date <= 2025-12-31`. Monthly aggregation uses the `mid` rate. Annual business-day means (5.8064, 8.3109, 11.0213, 14.2012, 12.5023) match reference values within small tolerances.

## Monthly CPI inflation — official endpoint (empty)

- Endpoint suffix: `cpi-inflation-monthly`
- Full URL: `https://www.statsgh.com/api/data/cpi-inflation-monthly?format=csv`
- Accessed: 2026-11-20
- Frequency: Monthly
- Source institution: Ghana Statistical Service, via StatsGH
- Licence: CC BY 4.0
- Local file: `data/raw/cpi_inflation_monthly_api.csv`
- Rows / columns: 0 / 6 (`kind`, `period`, `value`, `article_slug`, `category_slug`, `source_count`)
- Notes: Data Vault marks this dataset "Not yet available"; header-only CSV retained as evidence. Fallback used (below).

## Monthly CPI inflation — StatsGH CPI tracker (fallback used)

- Source page: `https://www.statsgh.com/trackers/cpi`
- Embedded series keys: `imf_cpi_m` (IMF CPI dataset, Ghana Statistical Service index), `gss_cpi_m` (GSS release stored by StatsGH)
- Accessed: 2026-11-20
- Frequency: Monthly
- Source institution: IMF CPI dataset (Ghana Statistical Service index), via StatsGH; latest GSS release stored separately
- Licence: CC BY 4.0 (StatsGH); original IMF/GSS terms apply
- Local files: `data/raw/cpi_monthly_statsgh_tracker.csv` (extracted rows), `data/raw/statsgh_cpi_tracker.html` (evidence)
- Rows / columns: 318 / 6 (`series_key`, `period`, `value`, `unit`, `source`, `source_url`)
- 2021–2025 subset: 60 `imf_cpi_m` monthly rows, 0 missing, no duplicate months
- Notes: `gss_cpi_m` currently holds only 2026-10 (5.5%). For 2021–2025 the `imf_cpi_m` series is used. Annual means (9.96, 30.86, 39.02, 22.92, 14.60) differ slightly from IMF/WB annual figures (10.0, 31.9, 39.2, 22.9, 14.2); December 2022 is 52.1 vs the commonly quoted GSS 54.1. Document these vintage/rebasing differences in the report; do not back-adjust.

## Annual CPI inflation (validation only)

- Endpoint suffix: `cpi-inflation-annual`
- Full URL: `https://www.statsgh.com/api/data/cpi-inflation-annual?format=csv`
- Accessed: 2026-11-20
- Frequency: Annual
- Source institution: World Bank WDI (FP.CPI.TOTL.ZG) and IMF World Economic Outlook
- Licence: CC BY 4.0 (StatsGH); original World Bank/IMF terms apply
- Local file: `data/raw/cpi_inflation_annual.csv`
- Rows / columns: 113 / 7 (`series_key`, `period`, `value`, `unit`, `is_projection`, `source`, `source_url`)
- Notes: Used only to validate the monthly series and to document the vintage discrepancy. Not used as a modelling target (5 annual observations are insufficient).
