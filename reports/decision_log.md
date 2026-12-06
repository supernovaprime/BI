# Decision Log

Append an entry whenever a methodological or tooling choice is made. Template:

```
## <YYYY-MM-DD> — <short decision title>
- Context:
- Options considered:
- Chosen:
- Rationale:
- Consequences/limitations:
- Affects:
```

---

## 2026-11-20 — Python runtime and environment

- Context: Project requires a reproducible Python environment.
- Options considered: system Python; project-local virtual environment.
- Chosen: project-local `.venv` at the repository root, Python 3.14.4, `include-system-site-packages = false`.
- Rationale: isolates dependencies and makes the environment reproducible from `requirements.txt`.
- Consequences/limitations: every session must activate `.venv` before running the pipeline.
- Affects: `README.md`, `requirements.txt`, all scripts.

## 2026-11-20 — Project root location

- Context: Environment and documentation live at the repository root.
- Options considered: create a nested `ghana-macro-bi/` folder; use the repository root as the project root.
- Chosen: use the repository root (`BI/BI`) as the project root, with the standard `data/ notebooks/ src/ models/ reports/ tests/` tree.
- Rationale: the virtual environment and source documents already live there; avoids duplicating or moving the environment.
- Consequences/limitations: paths in scripts are relative to the repository root.
- Affects: folder layout, `README.md`, `ROADMAP.md`.

## 2026-11-20 — Tooling and library stack

- Context: Phase 0 requires a fixed set of libraries.
- Options considered: minimal install vs. full Jupyter-enabled stack.
- Chosen: `requests`, `pandas`, `numpy`, `matplotlib`, `seaborn`, `scikit-learn`, `statsmodels`, `jupyter`, `pytest`, pinned in `requirements.txt`.
- Rationale: matches the project guide; supports API access, cleaning, modelling, visualisation, tests, and exploration.
- Consequences/limitations: Jupyter is for exploration only; production logic must live in `src/`.
- Affects: `requirements.txt`, `src/`, `notebooks/`, `tests/`.

## 2026-11-20 — Raw data tracked by Git

- Context: `.gitignore` policy for data files.
- Options considered: track raw/processed CSVs; ignore data contents and keep placeholders.
- Chosen: ignore `data/raw/*`, `data/interim/*`, `data/processed/*`, keeping `.gitkeep` placeholders.
- Rationale: keeps the repository light and avoids committing data that can be regenerated; provenance is recorded in the data source log.
- Consequences/limitations: a fresh clone must run `pull_data.py` (and the cleaning step) to regenerate data.
- Affects: `.gitignore`, `data/`, `README.md`.

## 2026-11-20 — Git initialisation and commits

- Context: Phase 0 asks for Git initialisation and a first commit.
- Options considered: commit immediately; leave new files uncommitted pending explicit approval.
- Chosen: repository is already initialised (`main`, existing commit `5cbc767`); new scaffolding files left uncommitted.
- Rationale: committing is an explicit, user-authorised action.
- Consequences/limitations: scaffolding files (`README.md`, `.gitignore`, `requirements.txt`, `src/`, etc.) remain untracked until a commit is requested.
- Affects: Git history.

## 2026-11-20 — Verified StatsGH dataset endpoints

- Context: Phase 1 requires exact dataset suffixes before writing the pull script.
- Options considered: use the indicative names from the project documentation; verify against the live Data Vault.
- Chosen: verified `policy-rate`, `bog-fx-rates`, `cpi-inflation-monthly`, `cpi-inflation-annual`, `treasury-bill-rates`, `interbank-rate`, `commodity-prices`, `gold-price`.
- Rationale: the live Data Vault is authoritative; endpoint names must match exactly or requests return errors.
- Consequences/limitations: `cpi-inflation-monthly` is marked "Not yet available"; `bog-fx-rates` stores only 20 recent business days. Both need fallbacks.
- Affects: `src/config.py`, `src/pull_data.py`, `reports/data_source_log.md`.

## 2026-11-20 — CPI path: StatsGH tracker monthly series (Path B alternative)

- Context: The official `cpi-inflation-monthly` endpoint returned a header-only CSV (0 rows), so the target variable was not available from the API.
- Options considered: manual digitisation of GSS monthly PDFs (Path B); annual-only pivot (Path C); StatsGH CPI tracker embedded monthly series.
- Chosen: use the monthly `imf_cpi_m` series embedded in the StatsGH CPI tracker for 2021–2025 (60 observations).
- Rationale: it is the same source family (GSS index via IMF, published by StatsGH), covers every month in the model window, and avoids a manual PDF transcription with its own error risk. Path C is unnecessary because a usable monthly series exists.
- Consequences/limitations: the series is an IMF vintage; December 2022 is 52.1 vs the commonly quoted GSS 54.1, the 2022 annual mean is 30.86 vs 31.9, and the 2025 mean is 14.60 vs 14.2. These must be documented as data-quality caveats; no back-adjustment.
- Affects: `src/pull_data.py`, `data/raw/cpi_monthly_statsgh_tracker.csv`, `reports/data_source_log.md`, future data-quality section.

## 2026-11-20 — FX path: Bank of Ghana historical table

- Context: The StatsGH `bog-fx-rates` dataset contains only the most recent 20 business days (380 rows across 19 pairs), which cannot support a 2021–2025 monthly model.
- Options considered: use StatsGH recent only (insufficient); World Bank annual (too coarse); Bank of Ghana historical interbank FX table; third-party aggregator.
- Chosen: scrape the Bank of Ghana historical interbank FX table via its wpDataTables AJAX endpoint, filter to USDGHS, use the `mid` rate.
- Rationale: authoritative primary source, business-day frequency, complete 2021–2025 coverage (1,238 rows), and annual means match the reference table closely.
- Consequences/limitations: the request needs the page nonce, the date filter's upper bound is unreliable (returns 2026 rows), and BoG has no explicit open licence. Cleaning must enforce the 2021-01-01 to 2025-12-31 window; report should cite BoG and note terms.
- Affects: `src/pull_data.py`, `data/raw/usd_ghs_bog.csv`, `reports/data_source_log.md`, Phase 2 cleaning.

## 2026-11-20 — Raw file naming and request logging

- Context: Phase 1 needs reproducible, traceable raw artefacts.
- Options considered: name files after endpoints; name after content; log requests in a separate CSV.
- Chosen: content-based names (`policy_rate.csv`, `usd_ghs_bog.csv`, `cpi_monthly_statsgh_tracker.csv`, `cpi_inflation_annual.csv`), keep the empty API CSV and HTML/JSON evidence, and append every request to `reports/request_log.csv`.
- Rationale: content names are stable across endpoint renames; evidence files support audit; the request log speeds debugging.
- Consequences/limitations: the log appends across runs; raw data remains excluded from Git by policy.
- Affects: `data/raw/`, `reports/request_log.csv`, `src/pull_data.py`.

## 2026-11-20 — FX monthly aggregation: arithmetic mean of business-day mid rates

- Context: BoG supplies daily USDGHS rates; the model needs one value per month.
- Options considered: month-end value; monthly average; last available value.
- Chosen: arithmetic mean of daily `mid` within each calendar month.
- Rationale: averaging smooths day-to-day noise and is the most defensible monthly macro aggregation; month-end values depend on a single trading day.
- Consequences/limitations: monthly averages can lag sharp within-month movements; annual means still match reference values closely.
- Affects: `src/clean_features.py`, `data/processed/cleaned_data.csv`, `reports/phase2_cleaning_report.md`.

## 2026-11-20 — Policy-rate alignment: month-end last known, lag-1 feature

- Context: MPC decisions occur roughly six times per year and must be mapped to a monthly grid.
- Options considered: month-start value; month-end last known; linear interpolation.
- Chosen: for each month, use the last rate effective on or before the month-end date; then create `policy_rate_lag1` for modelling.
- Rationale: carries only known information forward; the lag prevents same-month policy decisions from leaking into the prediction for that month. The charter explicitly specifies policy-rate lag-1.
- Consequences/limitations: the monthly series is an assumption (constant between meetings), not an observed monthly rate. September 2025 has two effective dates (21.5 on 2025-09-17, 18.0 on 2025-09-18); month-end alignment uses 18.0.
- Affects: `src/clean_features.py`, `src/config.py`, `data/processed/cleaned_data.csv`, Phase 3 features.

## 2026-11-20 — Lag set and anti-leakage feature list

- Context: the model must not use same-month target or same-month drivers.
- Options considered: current-month features; lag-only features; mixed.
- Chosen: model features are `policy_rate_lag1`, `usd_ghs_lag1`, `usd_ghs_lag3`, `inflation_lag1`. Current-month `policy_rate` and `usd_ghs` remain in the cleaned dataset for descriptive context but are excluded from `config.FEATURES`.
- Rationale: lag-only features make the model honest and align with the charter (policy rate lag-1; FX lag-1 and lag-3). Inflation lag-1 captures persistence.
- Consequences/limitations: the first three months of 2021 are lost to lag construction; feature set may omit contemporaneous information by design.
- Affects: `src/config.py`, `src/clean_features.py`, Phase 3 modelling, `tests/test_clean_features.py`.

## 2026-11-20 — Row retention after lag construction

- Context: lags create missing values at the start of the series.
- Options considered: drop incomplete rows; impute; backfill.
- Chosen: drop rows with missing values in required modelling columns; 3 rows dropped (2021-01 to 2021-03), leaving 57 rows (2021-04 to 2025-12).
- Rationale: simple, defensible, avoids invented values, and loses only three observations.
- Consequences/limitations: sample starts in April 2021 rather than January; document in the report.
- Affects: `data/processed/cleaned_data.csv`, `reports/phase2_cleaning_report.md`, Phase 3 sample size.

## 2026-11-20 — Outlier policy: retain all observations

- Context: the 2021–2025 window contains large FX moves and the 2025 disinflation.
- Options considered: exclude |z| > 3; winsorise; retain.
- Chosen: retain all observations. No column had |z| > 3.
- Rationale: macro extremes in this period are genuine economic events, not measurement errors; excluding them would remove the structural break that motivates the project.
- Consequences/limitations: models will face genuine volatility; report should discuss it rather than treat it as noise.
- Affects: `src/clean_features.py`, `reports/phase2_cleaning_report.md`, Phase 3/4 interpretation.

## 2026-11-20 — Chronological split is fixed and non-negotiable

- Context: time-series data require a strictly future holdout to avoid leakage.
- Options considered: random train-test split; chronological holdout; rolling-origin holdout.
- Chosen: train `date < 2024-01-01` (33 rows, 2021-04 to 2023-12); test `date >= 2024-01-01` (24 rows, 2024-01 to 2025-12). No shuffle; no overlap; same rows and features for both primary models.
- Rationale: the brief requires a chronological split; a random split would let the model see the future and invalidate the comparison.
- Consequences/limitations: the test period is a distinct disinflation regime and the training set is small (33 rows); both facts limit statistical power and are discussed in the Phase 3 report.
- Affects: `src/train_models.py`, `src/config.py`, all Phase 3/4 outputs, `tests/test_train_models.py`.

## 2026-11-20 — Primary models: default Linear Regression and default Random Forest

- Context: the brief asks for an interpretable linear baseline and a non-linear benchmark at ~55 observations.
- Options considered: tuned RF only; default RF; multiple non-linear models.
- Chosen: `LinearRegression()` and `RandomForestRegressor(n_estimators=100, random_state=42)` on the same lag-only features and level target. CV tuning and shallow-depth variants are reported as sensitivity checks, not as replacements.
- Rationale: matches the brief and the “robust at small sample size, minimal tuning” rationale for RF; avoids test-set model shopping.
- Consequences/limitations: the default RF overfits and extrapolates poorly; this is reported as a finding, not hidden by switching models after seeing the test set.
- Affects: `src/train_models.py`, `reports/model_comparison.csv`, `reports/phase3_model_report.md`, Phase 4 narrative.

## 2026-11-20 — Persistence baseline is required for context

- Context: inflation is highly inertial; a model can look “good” in R² while adding no value over last month's value.
- Options considered: no baseline; train-mean baseline; persistence baseline.
- Chosen: include persistence (`inflation_lag1`) as the primary benchmark, and train-mean as a secondary sanity check.
- Rationale: persistence is the strongest naive forecast for a persistent monthly series and directly answers “did the models beat the obvious benchmark?”
- Consequences/limitations: persistence beats both specified models on the test set; this is a valid and important finding for the report.
- Affects: `src/train_models.py`, `reports/model_comparison.csv`, `reports/model_sensitivity.csv`, Phase 4 narrative.

## 2026-11-20 — CV protocol: expanding-window TimeSeriesSplit on training data only

- Context: 33 training rows are too few for a single holdout to support tuning or stability claims.
- Options considered: K-fold CV; leave-one-out; expanding-window time-series CV.
- Chosen: `TimeSeriesSplit(n_splits=3, test_size=6)` on the training set only, giving 15/21/27-month training windows and 6-month validation windows. The holdout test set is never used for tuning.
- Rationale: preserves time order, gives every validation block a meaningful training history, and avoids leakage.
- Consequences/limitations: only three folds and small validation blocks; CV MAE is noisy and is used for ranking and diagnostics, not as a precise performance estimate.
- Affects: `src/train_models.py`, `reports/cv_results.csv`, `reports/model_tuning.csv`, `reports/phase3_model_report.md`.

## 2026-11-20 — RF tuning and sensitivity variants

- Context: the default RF may overfit; the brief permits a small number of trees and an optional shallow-depth check.
- Options considered: default only; shallow-depth only; grid-search tuning; target transformation.
- Chosen: keep the default RF as the primary model; report a 48-combination `GridSearchCV` (level target), a shallow-depth variant, and persistence-anchored RF variants (residual target). The level-target best parameters were `max_depth=None`, `max_features=0.75`, `min_samples_leaf=1`, `n_estimators=100` (CV MAE 8.190); this did not rescue test performance.
- Rationale: intensive testing without changing the primary specification; the anchored variants diagnose whether the RF failure is due to extrapolation.
- Consequences/limitations: no level-target RF variant beat persistence; the anchored RF improved test MAE from 6.079 to 1.489 but still trailed persistence (1.267). The anchored variants are diagnostics, not primary models.
- Affects: `src/train_models.py`, `src/config.py`, `reports/model_sensitivity.csv`, `reports/model_tuning.csv`, `reports/phase3_model_report.md`.

## 2026-11-20 — Linear Regression diagnostics and multicollinearity caveat

- Context: coefficients are only interpretable if collinearity and residual behaviour are checked.
- Options considered: sklearn coefficients only; add statsmodels inference; add VIF/condition number.
- Chosen: report OLS coefficients, standard errors, p-values, 95% CIs, VIF, condition number, Durbin-Watson, and residual normality tests. sklearn and statsmodels coefficients are asserted equal in code.
- Rationale: makes the interpretation honest; high VIF and condition number show that policy-rate and FX coefficients are unstable.
- Consequences/limitations: only `inflation_lag1` is significant at the 5% level; policy rate and FX coefficients are not robust. Residuals are non-normal, so p-values are indicative only.
- Affects: `src/train_models.py`, `reports/coefficients.csv`, `reports/linear_regression_summary.txt`, `reports/phase3_model_report.md`.

## 2026-11-20 — Metrics and artefact persistence

- Context: the brief requires R² and MAE; overfitting and forecast-error context need more.
- Options considered: R²/MAE only; add RMSE/MAPE; add train-test gaps.
- Chosen: report R², MAE, RMSE, MAPE, maximum absolute error, train-test MAE gap, and CV MAE mean/std. Persist the primary LR/RF models plus tuned variants and a metadata JSON.
- Rationale: R² alone can hide large errors; MAE and RMSE are in interpretable percentage points, and the gap exposes overfitting.
- Consequences/limitations: small test set makes all metrics uncertain; models are saved for reproducibility but are not deployed.
- Affects: `src/train_models.py`, `reports/model_comparison.csv`, `reports/model_sensitivity.csv`, `models/`.

## 2026-11-20 — Final Phase 4 figure set

- Context: the brief requires three figures, with optional residual and context charts; the Phase 3 results need a visual benchmark comparison.
- Options considered: required three only; required three plus optional residual; add context, scatter, and error-comparison extras.
- Chosen: seven figures — (1) actual vs predicted, (2) RF importance (impurity + test permutation), (3) correlation heatmap, (4) LR residuals, (5) macro context, (6) inflation vs lagged policy/FX scatter, (7) test MAE/RMSE comparison.
- Rationale: the extras answer the “why” behind the model failure (extrapolation, structural break, multicollinearity) without changing the primary model comparison.
- Consequences/limitations: Figure 1 keeps exactly three lines (actual, LR, RF) as specified; persistence is quantified in Figure 7 and the narrative rather than added as a fourth line.
- Affects: `src/evaluate.py`, `reports/figures/fig1…fig7*.png`, `reports/phase4_evaluation_report.md`, `reports/phase4_figure_manifest.csv`.

## 2026-11-20 — Materiality threshold for model comparison

- Context: “better” must mean something concrete at a 24-month test size.
- Options considered: statistical significance testing; purely qualitative judgement; an absolute/relative MAE threshold.
- Chosen: treat a difference as material if it is at least **1.0 pp of MAE** or at least **20% relative MAE**. Differences below this are described as marginal or not distinguishable.
- Rationale: a fixed pp threshold is interpretable for inflation, and the relative threshold prevents over-reading small differences when the base error is low.
- Consequences/limitations: the threshold is a reporting convention, not a significance test; the small sample still limits inference.
- Affects: `reports/phase4_evaluation_report.md`, Phase 6 report narrative.

## 2026-11-20 — Phase 4 narrative conclusion: no material non-linear advantage

- Context: the evaluation must commit to an evidence-based answer to the research question.
- Options considered: claim linear transmission; claim non-linear transmission; report no material advantage either way.
- Chosen: report that the evidence does **not** support a material non-linear advantage. Linear Regression materially beats the default Random Forest (test MAE 2.684 vs 6.079 pp), but persistence beats both (1.267 pp). The RF failure is an extrapolation failure; a persistence-anchored RF improves to 1.489 pp but still does not beat persistence.
- Rationale: the ranking is consistent across holdout and CV, and the anchored-RF diagnostic isolates extrapolation as the cause of the forest failure.
- Consequences/limitations: this is not proof that transmission is linear; it is evidence that a non-linear model does not improve forecasts in this small, regime-shifting sample. The report states this caveat explicitly.
- Affects: `reports/phase4_evaluation_report.md`, `notebooks/04_evaluation_visuals.ipynb`, Phase 6 discussion/conclusion.

## 2026-11-20 — Evaluation script consumes saved artefacts only

- Context: Phase 4 must not silently retrain or re-split, or the figures may not correspond to the Phase 3 metrics.
- Options considered: recompute models in `evaluate.py`; load saved predictions/metrics; load persisted models.
- Chosen: `src/evaluate.py` reads `predictions.csv`, `model_comparison.csv`, `model_sensitivity.csv`, `coefficients.csv`, `importances.csv`, and `cleaned_data.csv`; it does not fit any model.
- Rationale: guarantees that figures and metrics are based on the same artefacts and keeps evaluation deterministic.
- Consequences/limitations: if Phase 3 artefacts change, Phase 4 must be rerun after Phase 3; this is documented in the run order.
- Affects: `src/evaluate.py`, `reports/figures/`, `reports/phase4_figure_manifest.csv`.

## 2026-11-20 — Chart standards and figure design choices

- Context: charts must be report-ready, not decoration.
- Options considered: default matplotlib styling; custom consistent style; notebook-only charts.
- Chosen: consistent palette (actual black, LR blue, RF red, persistence grey), 200 dpi PNGs, labelled axes with units, legends, light grids, descriptive titles, and captions/narratives in the Phase 4 report. Twin axes are used only for the context chart (percentage points vs GHS/USD). Train/test colours are used consistently in the scatter and residual charts.
- Rationale: readability and comparability across figures; units are explicit; no chart is left without interpretation.
- Consequences/limitations: figures are static PNGs (no interactivity) because Phase 4 is report-oriented; Phase 5 is optional.
- Affects: `src/evaluate.py`, `reports/figures/`, `reports/phase4_evaluation_report.md`.

## 2026-11-20 — Automated checks for evaluation outputs

- Context: Phase 4 figures and inputs should not silently drift after Phase 3 changes.
- Options considered: no automated checks; visual inspection only; tests for artefacts, manifest, figure existence, and DPI.
- Chosen: `tests/test_evaluate.py` runs `evaluate.main()`, checks the 24-row test period, required cleaned columns, the seven-file manifest, figure file sizes, and PNG DPI ≥ 150.
- Rationale: catches missing Phase 3 artefacts and broken figure exports before the report is assembled.
- Consequences/limitations: the test regenerates figures, so it takes a few seconds; it checks structure and export quality, not aesthetic judgement.
- Affects: `tests/test_evaluate.py`, `reports/phase4_evaluation_report.md`.

## 2026-11-30 — Phase 5 tool: Streamlit

- Context: Phase 5 is optional; it should add an interactive BI artefact without threatening the report timeline.
- Options considered: Streamlit; Panel; no dashboard.
- Chosen: Streamlit 1.67.0, entry point `src/dashboard.py`.
- Rationale: shortest path from the existing pandas/Matplotlib artefacts to a local interactive page; no front-end code, database, or deployment; supports a full-page smoke test via `streamlit.testing.v1.AppTest`.
- Consequences/limitations: Streamlit is an optional delivery layer, not a replacement for the report or pipeline; the dashboard runs locally only.
- Affects: `src/dashboard.py`, `requirements.txt`, `README.md`, `tests/test_dashboard.py`.

## 2026-11-30 — Phase 5 scope boundary

- Context: dashboards invite scope creep.
- Options considered: full app with auth/database/deployment; minimal local analytical dashboard.
- Chosen: minimal local dashboard — date-range selector, macro trends, model-comparison table/chart, RF importance, test predictions, selected/prediction data downloads, and method/limitations notes. No auth, database, write-back, deployment, or retraining.
- Rationale: satisfies the BI delivery goal while protecting Phase 6 time; all content is derived from already-verified Phase 2/3/4 artefacts.
- Consequences/limitations: no persistent user state and no production hardening; the date selector filters the macro/export view, while model metrics remain on the fixed test period.
- Affects: `src/dashboard.py`, `reports/phase5_dashboard_report.md`, `README.md`.

## 2026-11-30 — Phase 5 reads saved artefacts only

- Context: the dashboard must not produce numbers that disagree with the report.
- Options considered: retrain inside the dashboard; load saved metrics/predictions/importances.
- Chosen: load `cleaned_data.csv`, `predictions.csv`, `model_comparison.csv`, and `importances.csv`; no model fitting and no network calls.
- Rationale: guarantees consistency with Phase 3/4 and keeps page loads fast and deterministic.
- Consequences/limitations: if Phase 3 artefacts change, the dashboard updates automatically but its narrative must be rechecked; missing artefacts stop the page with an explicit error.
- Affects: `src/dashboard.py`, `tests/test_dashboard.py`.

## 2026-12-06 — Phase 5B contract: adapt to the existing four-feature models

- Context: the Phase 5B brief assumed five features (`policy_rate`, `usd_ghs`, `usd_ghs_lag1`, `usd_ghs_lag3`, `inflation_lag1`), but the saved Phase 3 models were trained on four lag-only features (`policy_rate_lag1`, `usd_ghs_lag1`, `usd_ghs_lag3`, `inflation_lag1`).
- Options considered: retrain a five-feature model; silently substitute current values for lagged features; adapt the API/UI to the existing four-feature model.
- Chosen: adapt to the existing four-feature models. The API accepts three UI inputs (`policy_rate`, `usd_ghs`, `inflation_lag1`), maps them into `policy_rate_lag1`, `usd_ghs_lag1`, and `inflation_lag1`, and derives `usd_ghs_lag3` from `models/recent_fx.json` at `T-2`.
- Rationale: preserves the “no retraining / no new models” rule, keeps the three-control UI, and keeps the backend consistent with the artefacts and metrics already reported.
- Consequences/limitations: the brief’s five-feature wording is not the trained model contract; the deviation and mapping must be explicit in the API metadata, backend README, and report. Retraining remains an explicitly out-of-scope alternative.
- Affects: `ROADMAP.md` Phase 5B; future `backend/model_loader.py`, `backend/main.py`, `models/model_metadata.json`, `README.md`.

## 2026-12-06 — Phase 5B data files: generated from verified cleaned data

- Context: `models/recent_fx.json` and `frontend/public/historical_inflation.json` were missing; the brief forbids invented or placeholder data.
- Options considered: wait for user-supplied files; generate from the existing verified Phase 2 dataset; use synthetic values.
- Chosen: generate both files from `data/processed/cleaned_data.csv` with a deterministic preparation script. `recent_fx.json` contains the last four monthly USD/GHS values, most recent last; `historical_inflation.json` contains `{date, value}` rows from the cleaned series.
- Rationale: the values are traceable to the already-validated pipeline; no new data are invented; the files can be regenerated if the cleaned dataset changes.
- Consequences/limitations: `models/recent_fx.json` is generated now. The frontend JSON is deliberately deferred because the frontend scaffold is not started; `backend/prepare_artefacts.py` will generate it when frontend work begins. Both are snapshots tied to the current cleaned dataset.
- Affects: `backend/prepare_artefacts.py`, `models/recent_fx.json`, `frontend/public/historical_inflation.json`, `README.md`.

## 2026-12-06 — Phase 5B artefact naming: loader accepts both names

- Context: the brief expects `models/lr_model.joblib` and `models/rf_model.joblib`; the pipeline writes `models/linear_regression.joblib` and `models/random_forest.joblib`.
- Options considered: rename the pipeline outputs; create duplicate aliases; make the loader resolve either naming convention.
- Chosen: keep the existing filenames and have `model_loader.py` resolve the brief’s names first, then fall back to the existing names.
- Rationale: avoids duplicate binaries and preserves Phase 3/4 reproducibility; the loader still fails clearly if neither file exists.
- Consequences/limitations: the fallback must be documented and tested.
- Affects: `backend/model_loader.py`, `backend/README.md`, `ROADMAP.md`.
