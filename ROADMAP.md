# Ghana Macro-Financial Transmission BI Dashboard — ROADMAP

**Version:** 2.0 (verbose, gap-complete scaffold)  
**Status:** Phases 0–5A complete; Phase 5B backend complete and tested, with the React/TypeScript frontend intentionally deferred to the final implementation step; Phase 6 (report/demo/defense) follows.  
**Sources of truth:** `Project_Documentation.odt` (project charter) + `GUIDELINES.md` (implementation guide) + this roadmap (execution plan)  
**Target project folder:** repository root `BI/BI` (environment + source docs already live here)  
**Governing rule:** Do not skip phases. Do not build a downstream artefact before the phase that supplies its input. Every phase ends at a **gate**; do not cross the gate until all exit criteria are met and recorded.

---

## Table of Contents

0. How to Use This Roadmap
1. Project Charter Summary
2. Global Definition of Done & Acceptance Criteria
3. Deliverables Matrix
4. Phase Dependency Graph
5. Conventions, Naming & Artefact Registry
6. Phase 0 — Environment, Repository & Tooling (Week 1, Days 1–2)
7. Phase 1 — Data Acquisition (Weeks 1–2)
8. Phase 2 — Cleaning & Feature Engineering (Weeks 3–4)
9. Phase 3 — Model Training (Weeks 5–6)
10. Phase 4 — Evaluation & Visualisation (Weeks 7–9)
11. Phase 5 — Optional Interactive Dashboard (Week 10)
12. Phase 6 — Documentation, Demo & Defense (Weeks 11–16)
13. Feature Planning (Epics, Stories, Acceptance Criteria)
14. Data Dictionary & Schema Contracts
15. API Contract, Rate Limiting & Failure Handling
16. Decision Log (must be maintained)
17. Risk Register (expanded)
18. Data Validation Reference
19. Testing Plan
20. Reproducibility Manifest
21. Git & Version-Control Workflow
22. Weekly Cadence, Timeline & Buffer Policy
23. Quality Checklist (pre-submission)
24. Submission Checklist
25. Defense Preparation
26. Glossary
27. Appendices (templates & open questions)

---

## 0. How to Use This Roadmap

- **Read top to bottom once**, then execute phase by phase.
- Each phase is structured identically: **Purpose → Inputs → Tasks (checklist) → Decisions to record → Outputs → Exit criteria (gate) → Common pitfalls → Effort**.
- **Checkboxes** (`[ ]`) are execution units. Tick them off in your working copy.
- **Decisions to record** must be written into `reports/decision_log.md` (Section 16). Untracked decisions are treated as undefined.
- **Gates are hard stops.** If a gate fails, fix it before moving on. The most common student failure is building a model on data that was never validated.
- **Verbosity is intentional.** This document is designed to eliminate ambiguity; you should never need to guess "what next".

---

## 1. Project Charter Summary

**Title:** Ghana Macro-Financial Transmission BI Dashboard — A Comparative Study of Linear Regression and Random Forest in Predicting Inflation and Exchange Rate Dynamics.

**Course / Programme / Institution:** Business Intelligence; BSc Information Systems and Technology, Year 3; University of Mines and Technology (UMaT), Tarkwa.

**Research question:** Can simple, interpretable machine-learning models capture the relationship between monetary policy instruments (policy rate), exchange rate movements, and inflation in a small open economy undergoing rapid stabilization — and does the relationship appear linear or non-linear?

**Core hypothesis framing:** The comparison is the product. The project does not require either model to "win"; it reports whether transmission during Ghana's 2025 disinflation looks linear (LR adequate) or non-linear (RF materially better).

**Data:** Monthly time-series 2021–2025 (≈60 observations): headline CPI inflation (`inflation_yoy`, target), BoG policy rate (`policy_rate`), USD/GHS exchange rate (`usd_ghs`), optional broad money growth (`m2_growth`). Source: StatsGH API (Bank of Ghana + Ghana Statistical Service; no auth; 60 req/min; CC BY 4.0).

**Models:** Linear Regression (interpretable baseline) vs RandomForestRegressor (non-linear benchmark; `n_estimators=100`, `random_state=42`).

**Split:** Chronological — train 2021–2023, test 2024–2025. Never random.

**Metrics:** Test R², test MAE; LR coefficients; RF feature importances. Optional: residual diagnostics, train-vs-test gap.

**In scope:** monthly data 2021–2025; two models; chronological split; static matplotlib/seaborn figures; optional Panel/Streamlit layer.
**Out of scope:** causal inference; deep learning; real-time streaming; policy recommendations; forecasting beyond the test period; XGBoost.

**Fallback plan (documented, not optional to know):**
1. Monthly CPI unavailable → manually digitise GSS monthly CPI press releases into CSV.
2. Only annual CPI available (n=5, too small) → pivot to the Commodity Price & Trade project (cocoa/gold/oil vs exchange rate on StatsGH daily/monthly data), and document the pivot.

---

## 2. Global Definition of Done & Acceptance Criteria

A phase is **Done** only when ALL of the following are true:

1. Every task checkbox in the phase is ticked.
2. Every "decision" listed for the phase is written in `reports/decision_log.md` with a one-line rationale.
3. Every listed output artefact exists at its exact path and is non-empty.
4. The phase's exit criteria (gate) have been verified and recorded.
5. The next phase's inputs are demonstrably available (spot-check one file open).

Project-level acceptance:
- Pipeline runs end-to-end from the terminal in this order: **pull → clean → train → evaluate**, with no notebook dependency.
- `data/raw/` is byte-for-byte the original API output (never edited).
- Train/test split is chronological and identical across both models.
- R² and MAE reported for both models on the same test set.
- Three required figures exist and each has a caption + narrative paragraph.
- Report contains data quality + limitations sections.
- All sources cited with licence (CC BY 4.0; StatsGH + original source).
- Demo video shows the terminal pipeline running.

---

## 3. Deliverables Matrix

| # | Deliverable | Path | Produced in | Reveals |
|---|---|---|---|---|
| D1 | Data-pull script | `src/pull_data.py` | Phase 1 | ETL / API competence |
| D2 | Cleaning/feature script | `src/clean_features.py` | Phase 2 | data engineering discipline |
| D3 | Training script | `src/train_models.py` | Phase 3 | modelling competence |
| D4 | Evaluation script | `src/evaluate.py` | Phase 4 | analysis + visualisation |
| D5 | Shared config | `src/config.py` | Phase 0/1 | maintainability |
| D6 | Utilities | `src/utils.py` | as needed | code hygiene |
| D7 | Raw datasets | `data/raw/*.csv` | Phase 1 | provenance |
| D8 | Cleaned dataset | `data/processed/cleaned_data.csv` | Phase 2 | modelling readiness |
| D9 | Predictions | `data/processed/predictions.csv` | Phase 3 | reproducibility |
| D10 | Metrics table | `reports/model_comparison.csv` | Phase 3 | result summary |
| D11 | Figures | `reports/figures/*.png` | Phase 4 | evidence |
| D12 | Decision log | `reports/decision_log.md` | continuous | governance |
| D13 | Data quality section | in report | Phase 6 | rigour |
| D14 | Report | `reports/final_report.pdf` (or docx) | Phase 6 | full argument |
| D15 | Demo video | `reports/demo_video.mp4` | Phase 6 | reproducibility proof |
| D16 | Defense slides | `reports/defense_slides.pdf` | Phase 6 | communication |
| D17 | Tests | `tests/test_*.py`, `backend/tests/*` | Phases 1–5B | engineering maturity |
| D18 | README | `README.md` | Phase 0 | usability |
| D19 | Model-serving API | `backend/main.py` + `backend/*.py` | Phase 5B | backend/integration |
| D20 | React/TypeScript SPA | `frontend/` | Phase 5B | interactive frontend |
| D21 | API contract and frontend build checks | `backend/tests/`, `frontend` build | Phase 5B | integration discipline |

---

## 4. Phase Dependency Graph

```
Phase 0 (env + scaffold)
   └─> Phase 1 (API pull + raw inspection + CPI path decision)
          └─> Phase 2 (monthly alignment + lags + cleaned_data.csv)
                 └─> Phase 3 (chronological split + 2 models + metrics/predictions)
                        ├─> Phase 4 (figures + narrative)
                        │      ├─> Phase 5A (Streamlit prototype; optional)
                        │      ├─> Phase 5B (React/TS + FastAPI target; needs 5B.0 gate)
                        │      └─> Phase 6 (report/demo/slides; needs Phase 4)
                        └─> Phase 6 may start after Phase 4; Phase 5B never blocks the report.
```

**Hard dependency rules:**
- No `clean_features.py` before the CPI path is decided (Phase 1 gate).
- No modelling before `cleaned_data.csv` passes validation (Phase 2 gate).
- No figures before `predictions.csv` exists (Phase 3 gate).
- No report claims before figures + metrics exist.
- Phase 5A and Phase 5B never block Phase 6; Phase 6 incorporates whichever UI is ready.
- No Phase 5B code before the 5B.0 contract/artefact gate is signed off.

---

## 5. Conventions, Naming & Artefact Registry

### 5.1 File & folder conventions
- Lowercase, snake_case filenames; no spaces.
- Raw files named exactly after endpoint: `policy_rate.csv`, `usd_ghs.csv`, `inflation.csv` (rename only at copy time; keep a mapping in the decision log).
- Processed artefacts prefixed by stage if ambiguous: `cleaned_data.csv`, `predictions.csv`.
- Figures: `fig1_actual_vs_predicted.png`, `fig2_rf_importance.png`, `fig3_corr_heatmap.png`, `fig4_lr_residuals.png`.
- One responsibility per script; shared logic in `utils.py`.

### 5.2 Column conventions (modelling dataset)
- `date` — monthly period, sorted ascending, one row per month.
- `inflation_yoy` — target, percentage points (e.g., 5.4 not 0.054).
- `policy_rate` — percent.
- `usd_ghs` — GHS per USD.
- `inflation_lag1`, `usd_ghs_lag1`, `usd_ghs_lag3` — lagged features.
- No index column duplicated; no unnamed columns.

### 5.3 Numerical conventions
- All rates in **percentage points**, not decimals. Document the unit policy once.
- Rounding only at presentation; keep full precision in CSVs.
- Seed = `42` everywhere randomness is used. State it in the report.

### 5.4 Artefact registry
Maintain a running table (in README or decision log) with: artefact path, produced by (script), input files, last regenerated date, and a checksum or row count. This is your reproducibility trail.

### 5.5 Notebook policy
- Notebooks (`notebooks/01_*` … `04_*`) are **exploration and debugging only**.
- No notebook may contain the only copy of any production logic.
- Each notebook ends with a short "Conclusions" markdown cell summarising what was learned.

---

## 6. Phase 0 — Environment, Repository & Tooling (Week 1, Days 1–2)

**Purpose:** Guarantee a reproducible, conflict-free workspace before code or data work begins.

**Inputs:** Python ≥ 3.10, pip, Git, code editor, internet access.

**Tasks**
- [x] Verify `python --version` ≥ 3.10; `pip --version`; `git --version`. — verified: Python 3.14.4, pip 25.1.1, Git 2.53.0.
- [x] Install VS Code (recommended) + Python and Jupyter extensions (or PyCharm Community). — installed by user.
- [x] Create project folder `ghana-macro-bi/` inside the repo. — using the repository root `BI/BI` as the project root (see decision log).
- [x] Create and activate a virtual environment (`.venv/`); note activation command in README. — `.venv` present at repo root; activation documented.
- [x] Install the exact library set: `requests pandas numpy matplotlib seaborn scikit-learn statsmodels jupyter pytest`. — all present in `.venv`.
- [x] Freeze dependencies to `requirements.txt` with pinned versions. — generated from `pip freeze`.
- [x] Create the full folder tree (Section 5.1 + GUIDELINES Section 3) with empty placeholders. — `data/`, `notebooks/`, `src/`, `models/`, `reports/figures/`, `tests/` created with placeholders.
- [x] Create `.gitignore` excluding `.venv/`, `__pycache__/`, `.ipynb_checkpoints/`, `data/raw/*` (policy choice — see decision), and large artefacts. — created.
- [x] Initialise Git (if not already) and make the first commit ("chore: scaffold project"). — repository already initialised on `main` (existing commit `5cbc767`); scaffold commit pending explicit approval.
- [x] Write `README.md`: overview, research question, data sources, install steps, run order, licence note. — created.
- [x] Create `reports/decision_log.md` with headers (date, decision, alternatives, rationale). — created and seeded with Phase 0 decisions.

**Decisions to record**
- Python version actually used. — 3.14.4 (recorded).
- Whether `data/raw/` is tracked in Git (recommended: do not track raw CSVs if sizeable/licence-sensitive; keep provenance notes instead). — contents ignored; placeholders kept (recorded).
- Virtual-env tool (venv vs conda) and activation command. — `venv`; `source .venv/bin/activate` (recorded).

**Outputs**
- Working venv; `requirements.txt`; full folder tree; `README.md`; `.gitignore`; existing first commit; seeded decision log.

**Exit criteria (gate)**
- `.venv` activates without errors; `pip freeze` matches `requirements.txt`; tree matches spec; README renders; decision log exists.

**Common pitfalls**
- Installing globally instead of in venv → later version conflicts.
- Creating files ad hoc instead of the specified tree → broken imports and unreproducible paths.
- Forgetting `.gitignore` → committing venv or raw data by accident.

**Effort:** 1–2 days.

---

## 7. Phase 1 — Data Acquisition (Weeks 1–2)

**Purpose:** Obtain authoritative raw data and decide the CPI path before any cleaning.

**Inputs:** Working venv; `src/config.py` (to be created); StatsGH Data Vault page.

**Tasks**

### 7.1 Verify API endpoints (blocking)
- [x] Open `https://www.statsgh.com/data-vault` in a browser.
- [x] Record the **exact** dataset suffixes for: interbank exchange rates, monetary policy rate, monthly CPI inflation. — `bog-fx-rates`, `policy-rate`, `cpi-inflation-monthly` (also `cpi-inflation-annual`).
- [x] Note the frequency, source institution, and licence for each. — recorded in `reports/data_source_log.md`.
- [x] Record any "not yet available" warnings verbatim. — monthly CPI: "Not yet available".
- [x] Test each endpoint once manually in a browser/curl and save the raw response. — responses saved under `data/raw/` and logged in `reports/request_log.csv`.

### 7.2 Create `src/config.py`
- [x] Base URL constant: `https://www.statsgh.com/api/data/`.
- [x] Endpoint-name constants (verified values only).
- [x] Path constants for `data/raw/`, `data/processed/`, `reports/`.
- [x] Feature list and target name constants.
- [x] Train/test boundary constant (`2024-01-01`).
- [x] Request timeout (30s) and seed (`42`).

### 7.3 Write `src/pull_data.py`
- [x] Read endpoints from config (no hardcoded names).
- [x] For each dataset: build URL, append `?format=csv`, GET with timeout.
- [x] Check status code; raise informative error including URL + status on failure.
- [x] Parse into a DataFrame; save to `data/raw/<name>.csv`; print row count + columns.
- [x] Wrap each dataset in its own try/except so one failure does not abort the rest.
- [x] Add a simple request log (timestamp, endpoint, status, rows) to aid debugging. — `reports/request_log.csv`.
- [x] Respect the 60 req/min limit (add a small sleep if you loop). — 1s pause between tasks.
- [x] Re-running must be idempotent (overwrite raw files, never append). — raw files overwritten; request log appends by design.

### 7.4 Resolve the CPI availability risk (gate)
- [x] Confirm whether monthly CPI endpoint returns usable data. — header-only CSV, 0 rows.
- [x] If unavailable → choose: **Path B** (manual GSS monthly extraction) or **Path C** (annual-only pivot to commodity project). — chose Path B alternative.
- [x] If Path B: locate monthly CPI press releases, define the manual extraction columns, and store as `data/raw/inflation_manual.csv`. — alternative used: StatsGH CPI tracker embedded monthly series saved to `data/raw/cpi_monthly_statsgh_tracker.csv` (manual GSS PDF extraction not needed).
- [ ] If Path C: stop this project track, record the pivot rationale, and re-scope to commodity vs exchange rate. — not applicable (Path B alternative succeeded).
- [x] **Do not proceed until this is decided and written down.** — see `reports/decision_log.md` and `reports/phase1_data_inspection.md`.

### 7.5 Inspect raw data (exploration notebook)
- [x] For each CSV record: exact column names, date column name, date format, frequency. — recorded in `reports/phase1_data_inspection.md`.
- [x] Count missing values and note their locations.
- [x] Sanity-check value ranges against Section 18 reference table.
- [x] Note obvious outliers or unit inconsistencies (decimal vs percentage).
- [x] Write findings in `notebooks/01_data_exploration.ipynb` Conclusions cell. — recorded in the notes file `reports/phase1_data_inspection.md` (allowed by the Phase 1 output specification).

**Decisions to record**
- Exact verified endpoint suffixes and the date verified.
- CPI path (A/B/C) and rationale.
- Raw-file naming mapping (endpoint → local filename).
- Whether manual extraction was used and its source URL/date.

**Outputs**
- `src/config.py`, `src/pull_data.py`.
- `data/raw/*.csv` (3 core files; + manual inflation if applicable).
- `notebooks/01_data_exploration.ipynb` with recorded schema findings.
- `reports/data_source_log.md` (endpoint, URL, access date, licence, frequency, source).

**Exit criteria (gate)**
- All intended raw files exist and are non-empty.
- Schema/frequency documentation complete.
- CPI path decided and recorded.
- At least one manual spot-check of a value against the reference table passes.

**Common pitfalls**
- Guessing endpoint names → 404s and silent empty files.
- Not checking status codes → saving HTML error pages as CSV.
- Using raw files later as if cleaned → leakage and confusion.

**Effort:** 1–2 weeks.

---

## 8. Phase 2 — Cleaning & Feature Engineering (Weeks 3–4)

**Purpose:** Produce a single monthly, leakage-safe modelling dataset and document every transformation.

**Inputs:** `data/raw/*.csv`; schema notes; CPI path decision.

**Tasks**

### 8.1 Monthly alignment
- [x] Parse all date columns to a consistent datetime type.
- [x] Define a canonical monthly period index covering Jan 2021–Dec 2025. — 60 month-start rows.
- [x] **Exchange rate (daily → monthly):** choose monthly **average** (default; rationale: smooths daily noise, defensible for macro). Compute and record. — business-day `mid` monthly mean; 60 values, no gaps.
- [x] **Policy rate (event → monthly):** forward-fill the most recent known rate into each month; document that this is an assumption, not observed monthly data. — month-end last-known via backward `merge_asof`; documented.
- [x] **Inflation (monthly):** confirm it is monthly y/y; align to the same period index. — `imf_cpi_m`, 60 monthly rows, percentage points.
- [ ] (Optional) **M2 growth:** if included, align monthly and forward-fill as appropriate. — not included (optional).
- [x] Check for duplicate months and resolve (keep one; document rule). — no duplicates; one row per month.

### 8.2 Lag features (anti-leakage)
- [x] Create `inflation_lag1` = prior month's inflation.
- [x] Create `usd_ghs_lag1` = prior month's exchange rate.
- [x] Create `usd_ghs_lag3` = exchange rate three months prior.
- [x] Keep a column-order convention: `date, inflation_yoy, policy_rate, usd_ghs, inflation_lag1, policy_rate_lag1, usd_ghs_lag1, usd_ghs_lag3` (plus optional M2 columns). — implemented in `config.CLEANED_COLUMNS`.
- [x] Verify lag correctness on 3 hand-checked rows (e.g., lag1(2021-03) == value(2021-02)). — hand-checked and automated for every row in `tests/test_clean_features.py`.

### 8.3 Missing values
- [x] Identify NaNs introduced by lags (first 3 rows at minimum). — 3 rows (2021-01 to 2021-03).
- [x] Drop those rows (default); record exact count and date range lost. — 3 dropped; retained 2021-04 to 2025-12 (57 rows).
- [x] Confirm no NaNs remain in any modelling column. — 0.
- [x] If any non-lag NaN exists, document its source and handling explicitly (do not silently drop). — none encountered.

### 8.4 Outliers
- [x] Inspect distributions of all modelling columns. — descriptive stats and z-scores computed.
- [x] Decide retain vs exclude per variable; record rationale (macro outliers are often real events, not errors — default retain). — retained; no |z| > 3.
- [x] If excluding, define the rule (e.g., z-score threshold) and the effect on row count. — not applicable (none excluded).

### 8.5 Write `src/clean_features.py`
- [x] Implement the above deterministically; take raw paths from config.
- [x] Output `data/processed/cleaned_data.csv`, sorted by date.
- [x] Print row count, date range, per-column NaN count, and a few sample rows.
- [x] No plotting or modelling in this script.

### 8.6 Validate cleaned data
- [x] Row count ≈ 55–58. — 57.
- [x] Date range begins 2021 and ends 2025. — 2021-04 to 2025-12.
- [x] Unit check: inflation around 5–54, not 0.05–0.54. — 5.4 to 52.1.
- [x] Compare 3 values (one per era) against Section 18. — 2021-12 = 12.6, 2023-12 = 23.2, 2025-12 = 5.4.
- [x] Confirm no NaNs in modelling columns. — 0.
- [x] Confirm one row per month, no gaps in the modelling window. — 57 consecutive months.

**Decisions to record**
- FX aggregation method (average vs month-end) + rationale. — recorded.
- Policy-rate forward-fill justification + limitation. — recorded.
- Lag choices and why current-month values were excluded. — recorded (including charter-required `policy_rate_lag1`).
- Dropped row count and reasons. — recorded.
- Outlier policy per variable. — recorded.

**Outputs**
- `data/processed/cleaned_data.csv`. — created.
- `notebooks/02_feature_engineering.ipynb` (exploration + validation). — created and executed.
- `reports/phase2_cleaning_report.md`. — created.
- Decision log entries for every choice above. — recorded.
- Optional interim file in `data/interim/`. — not used.

**Exit criteria (gate)**
- Cleaned CSV exists with required columns and no modelling NaNs.
- Validation checks all pass and are recorded.
- Every transformation is reproducible by running `clean_features.py`.

**Common pitfalls**
- Accidentally using current-month exchange rate → data leakage.
- Mixing decimal and percentage units across sources.
- Forward-filling forward in time (should use only past-known values).
- Dropping rows without recording how many.

**Effort:** 2 weeks.

---

## 9. Phase 3 — Model Training (Weeks 5–6)

**Purpose:** Train two models on the same features and split; produce metrics, predictions, coefficients, and importances.

**Inputs:** `data/processed/cleaned_data.csv` (validated).

**Tasks**

### 9.1 Chronological split
- [x] Train = rows with `date < 2024-01-01`. — 33 rows, 2021-04 to 2023-12.
- [x] Test = rows with `date >= 2024-01-01`. — 24 rows, 2024-01 to 2025-12.
- [x] Verify no overlap; print row counts per split. — enforced in `split_dataset` and tests.
- [x] Use identical feature list and identical split for both models. — both use `config.FEATURES`.
- [x] Do **not** shuffle; do **not** use random train_test_split. — strictly chronological.

### 9.2 Model A — Linear Regression
- [x] Instantiate `LinearRegression()` (no scaling required for interpretation here, but note the option).
- [x] Fit on train; predict on test.
- [x] Compute test R² and MAE. — test R² 0.720; MAE 2.684.
- [x] Extract coefficients mapped to feature names; record intercept.
- [x] Compute train metrics too (for over/underfitting context). — train R² 0.968; MAE 1.775.
- [x] Draft one interpretation sentence per coefficient (holding others constant). — in Phase 3 report, with multicollinearity caveat.

### 9.3 Model B — Random Forest
- [x] Instantiate `RandomForestRegressor(n_estimators=100, random_state=42)`.
- [x] Fit on train; predict on test.
- [x] Compute test R² and MAE; also train metrics. — test R² -0.612; MAE 6.079; train R² 0.989; MAE 1.040.
- [x] Extract feature importances; rank descending.
- [x] (Optional) Test a shallow-depth variant for overfitting sensitivity; report if used. — tested; no improvement; reported.
- [x] Compare importances vs LR coefficients; note discrepancies. — reported; persistence dominates RF; FX importance is not matched by stable LR coefficients.

### 9.4 Baselines & sanity checks (recommended, fills a gap)
- [x] Compute a **naive persistence baseline** (predict this month = last month's inflation / `inflation_lag1`) on the test set.
- [x] Record its R² and MAE. — test R² 0.932; MAE 1.267.
- [x] Use it to contextualise model performance ("did the models beat persistence?"). — neither specified model beats persistence.
- [x] Note if either model fails to beat persistence — this is a valid, reportable finding. — documented as the main Phase 3 result.

### 9.5 Save artefacts
- [x] `reports/model_comparison.csv`: model, R²_test, MAE_test, R²_train, MAE_train (one row per model; add baseline row).
- [x] `data/processed/predictions.csv`: date, actual, lr_pred, rf_pred (test period only). — plus persistence column.
- [x] A coefficients/importances table (`reports/coefficients.csv` and `reports/importances.csv`).
- [x] (Optional) Persist trained models to `models/` only if the report references reloaded models. — persisted LR, RF, tuned RF, anchored RF, and metadata.

### 9.6 Write `src/train_models.py`
- [x] Read config + cleaned data; perform split; train both; compute metrics; write outputs.
- [x] Deterministic (seed fixed); prints a concise results summary.
- [x] No plotting here (plots belong to Phase 4).

### 9.7 Additional validation performed
- [x] Expanding-window `TimeSeriesSplit` CV on training data only (3 folds, test_size=6).
- [x] 48-combination RF grid search on the level target; no test-set tuning.
- [x] Persistence-anchored RF diagnostic on residual target (default and CV-tuned).
- [x] OLS inference, coefficient standard errors, p-values, VIF, condition number, Durbin-Watson.
- [x] Train and test permutation importance.
- [x] Automated tests for split, metrics, predictions, coefficients, and importances.
- [x] Reproducibility check: consecutive runs produce identical CSV outputs.

**Decisions to record**
- Hyperparameters chosen (RF n_estimators, any depth limit) + justification. — recorded: default 100 trees primary; shallow and CV-tuned variants reported.
- Whether a persistence baseline was included. — recorded: included and became the strongest benchmark.
- Whether models were persisted or trained on the fly. — recorded: persisted to `models/`.

**Outputs**
- `reports/model_comparison.csv`. — created.
- `data/processed/predictions.csv`. — created.
- `reports/coefficients.csv`, `reports/importances.csv`. — created.
- `reports/model_sensitivity.csv`, `reports/cv_results.csv`, `reports/model_tuning.csv`. — created.
- `reports/linear_regression_summary.txt`. — created.
- `reports/phase3_model_report.md`. — created.
- `notebooks/03_model_training.ipynb`. — created and executed.
- Decision log entries. — recorded.

**Exit criteria (gate)**
- Metrics table has both models on the same test set.
- Predictions file row count == test set size.
- Coefficients and importances recorded and readable.
- Train/test gap noted for both models.

**Common pitfalls**
- Random split or shuffled data (leakage).
- Different feature sets across models.
- Reporting only the better model.
- Hiding poor R² instead of discussing it.

**Effort:** 2 weeks.

---

## 10. Phase 4 — Evaluation & Visualisation (Weeks 7–9)

**Purpose:** Turn metrics into evidence, and evidence into an analytical narrative that answers the research question.

**Inputs:** `predictions.csv`, metrics table, coefficients, importances, cleaned data.

**Tasks**

### 10.1 Required figures
- [x] **Figure 1 — Actual vs Predicted over time:** x = test dates; three lines (actual, LR, RF); legend; units = percentage points; title states the question. — `fig1_actual_vs_predicted.png`.
- [x] **Figure 2 — RF feature importance:** horizontal bar, sorted descending. — `fig2_rf_feature_importance.png`; impurity and test permutation panels.
- [x] **Figure 3 — Correlation heatmap:** pairwise feature/target correlations; annotate values; note multicollinearity (policy rate vs FX). — `fig3_correlation_heatmap.png`.
- [x] **Figure 4 (optional) — LR residual plot:** residuals vs predicted; look for structure. — `fig4_lr_residuals.png`.
- [x] (Recommended extra) **Figure 5 — Policy rate / FX / inflation trends 2021–2025** for context. — `fig5_context_trends.png`.
- [x] (Recommended extra) **Figure 6 — Scatter of inflation vs lagged FX/policy rate** to visually probe linearity. — `fig6_lagged_scatter.png`.
- [x] (Additional) **Figure 7 — Test MAE/RMSE comparison** including persistence. — `fig7_test_error.png`.

### 10.2 Chart quality standards
- [x] Every figure has a title stating what it shows (not just variable names).
- [x] Axes labelled with units (percentage points, GHS/USD, months).
- [x] Legend present when >1 line/series.
- [x] Light grid; readable font sizes; no clipped labels.
- [x] Saved at ≥150 dpi to `reports/figures/` with the agreed filenames. — 200 dpi.

### 10.3 Write `src/evaluate.py`
- [x] Load predictions + metrics; generate all figures deterministically.
- [x] Do not recompute the split or retrain (consume saved artefacts).
- [x] Print the output paths of every figure produced.

### 10.4 Analytical narrative (the marks live here)
For each figure write, in the report: **what it shows → why it looks that way → what it means for linear-vs-non-linear.**
- [x] Figure 1 narrative: which model tracked 2025 disinflation; where each erred. — in `reports/phase4_evaluation_report.md`.
- [x] Figure 2 narrative: which drivers the RF relied on; consistency with economic intuition.
- [x] Figure 3 narrative: multicollinearity; correlation strength with target.
- [x] Figure 4 narrative: residual randomness vs misspecification.
- [x] Synthesis paragraph: does the evidence favour linear or non-linear transmission? Both answers are valid; commit to an evidence-based claim. — no material non-linear advantage; persistence strongest.

### 10.5 Interpretation guardrails
- [x] State that coefficients are associations, not causal effects.
- [x] Note small-sample uncertainty when interpreting R²/MAE differences.
- [x] Distinguish "RF marginally better" from "RF materially better" with a concrete MAE difference in percentage points. — materiality = 1.0 pp or 20% relative; LR beats RF by 3.40 pp; persistence beats LR by 1.42 pp.

**Decisions to record**
- Final figure set and any extras included. — seven figures; recorded.
- How you judged "materially better" (threshold or qualitative reasoning). — 1.0 pp MAE / 20% relative; recorded.
- Narrative conclusion (linear vs non-linear) and the evidence basis. — no material non-linear advantage; recorded.

**Outputs**
- `reports/figures/fig1…fig7*.png`. — created.
- `src/evaluate.py`. — created.
- Draft analytical narrative (Markdown or report section). — `reports/phase4_evaluation_report.md`.
- `reports/phase4_figure_manifest.csv`. — created.
- `notebooks/04_evaluation_visuals.ipynb` (optional). — created and executed.

**Exit criteria (gate)**
- Three required figures (plus any extras) exist and open correctly.
- Each figure has a caption + narrative paragraph drafted.
- Narrative explicitly answers the research question with evidence.

**Common pitfalls**
- Pretty charts without captions or interpretation.
- Over-claiming causality or statistical significance.
- Cherry-picking the winning model.

**Effort:** 2–3 weeks.

---

## 11. Phase 5 — Interactive Dashboard (Week 10+)

**Purpose:** Demonstrate delivery of an interactive BI artefact. Phase 5A (Streamlit) is a completed prototype; Phase 5B is the target React/TypeScript + FastAPI implementation.

**Inputs:** `cleaned_data.csv`, metrics table, feature-importance data, saved models, API metadata.

### 11.1 Streamlit prototype (Phase 5A) — completed

**Tasks**
- [x] Choose Panel or Streamlit (pick one; justify briefly). — Streamlit 1.67.0; see Phase 5 report.
- [x] Build a date-range selector. — sidebar date input, 2021-04 to 2025-12.
- [x] Show the three series (inflation, policy rate, USD/GHS) for the selected range. — twin-axis macro chart.
- [x] Show the model comparison metrics table. — styled HTML table plus MAE/RMSE chart.
- [x] Show the RF feature-importance chart. — impurity and test-permutation panels.
- [x] (Optional) Show actual-vs-predicted for the test period. — with optional persistence line.
- [x] Add a short "How to run" note in README. — `streamlit run src/dashboard.py`.
- [x] Keep scope minimal; no auth, no database, no deployment requirement. — local-only; scope documented.

**Decisions to record**
- Tool chosen and why. — Streamlit; recorded.
- Scope boundary (what was deliberately excluded). — no auth/database/deployment/retraining; recorded.

**Outputs**
- A runnable dashboard script (e.g., `src/dashboard.py` or `app.py`). — `src/dashboard.py`.
- README run instructions. — added.
- `reports/phase5_dashboard_report.md`. — added.
- `tests/test_dashboard.py`. — added; 6 tests pass; full suite 23 passed.

**Exit criteria (gate)**
- Dashboard launches locally and renders all required elements.
- It does not break or replace the core pipeline.
- Report timeline still on track (if at risk, drop Phase 5).

**Common pitfalls**
- Scope creep into a "full app".
- Spending report-writing time on UI polish.

**Effort:** ≤1 week, optional.

### 11.2 Phase 5B — React/TypeScript frontend + FastAPI model service (target)

**Purpose:** Add a React/TypeScript single-page app backed by a thin FastAPI service that loads the saved models. A non-technical user adjusts three inputs and compares persistence, Linear Regression, and Random Forest side by side.

**Non-negotiables**
- No LLM, chatbot, or natural-language input anywhere in the system.
- No new models, retraining, refitting, or new algorithms. Load the existing saved artefacts.
- No invented data or placeholder artefacts. If a required file is missing, stop and ask.
- No silent feature defaults. If the metadata-defined feature vector cannot be built exactly, return a clear 422 error.
- Feature order must be read from `model_metadata.json`, not hardcoded.
- TypeScript strict mode; no `any` in prediction response types.
- Plain CSS or CSS modules only; no Tailwind/Material UI/etc.
- CORS for `http://localhost:5173` and `http://localhost:3000`.
- `.env.example` with `VITE_API_BASE_URL=http://localhost:8000`.
- No authentication, database, or external API calls at request time.

**Expected artefact inventory — pre-code gate**

| Brief expects | Current repository | Status |
|---|---|---|
| `models/lr_model.joblib` | `models/linear_regression.joblib` | Name differs |
| `models/rf_model.joblib` | `models/random_forest.joblib` | Name differs |
| `models/model_metadata.json` | exists and is enriched | Ready |
| `models/recent_fx.json` | generated from verified data | Ready |
| `frontend/public/historical_inflation.json` | not created yet | Deferred until the frontend scaffold is agreed |

**Feature-contract warning (blocking).** The brief lists five features
`[policy_rate, usd_ghs, usd_ghs_lag1, usd_ghs_lag3, inflation_lag1]`. The saved
models were trained on four lag-only features
`[policy_rate_lag1, usd_ghs_lag1, usd_ghs_lag3, inflation_lag1]`. Do not
retrain or silently substitute features. The exact mapping must be agreed
before any Phase 5B code is written.

**Chosen resolution (confirmed 2026-12-06):** keep the saved four-feature
models and expose three user controls, with an explicit metadata-driven
mapping:

| UI control | Model feature | Source |
|---|---|---|
| Policy rate | `policy_rate_lag1` | request value (current month) |
| USD/GHS | `usd_ghs_lag1` | request value (current month) |
| — | `usd_ghs_lag3` | `recent_fx.json` value at `T-2` |
| Last month's inflation | `inflation_lag1` | request value |

This preserves the “no retraining” rule and the three-control UI. The
alternative — retraining a five-feature model — is rejected unless the user
explicitly authorises a Phase 3 rerun and re-evaluation.

#### 11.2.1 Phase 5B.0 — Contract reconciliation and artefact gate (blocking)

Before writing any Phase 5B code:
- [x] Confirm the expected artefact files and record which exist, which are missing, and which need canonical aliases.
- [x] Print the feature order from `model_metadata.json` and record it; do not hardcode order in the backend. — actual order confirmed: `policy_rate_lag1`, `usd_ghs_lag1`, `usd_ghs_lag3`, `inflation_lag1`.
- [x] Resolve the four-feature vs five-feature contract and record the decision. — adapt to existing four-feature models.
- [x] Add test metrics, train/test dates, feature min/max, and the explicit input-to-feature mapping to the API metadata without retraining. — done by `backend/prepare_artefacts.py`.
- [ ] Confirm `models/recent_fx.json` (last four monthly USD/GHS values, most recent last) and `frontend/public/historical_inflation.json` (`[{date, value}]`) are real data, not placeholders. — `models/recent_fx.json` is generated; the frontend JSON is deferred until the frontend scaffold is agreed.
- [x] Decide whether to create canonical `lr_model.joblib` / `rf_model.joblib` aliases or make the loader accept both names. — loader accepts both names.
- [x] Record the decision in `reports/decision_log.md`.
- [x] **User confirmed the three blocking choices on 2026-12-06; Phase 5B code may proceed.**

If `model_metadata.json` is missing or malformed, the backend must fail at
startup with a clear message; it must not infer feature order or fill values.

#### 11.2.2 Phase 5B.1 — FastAPI backend

Deliverables, in this order:
- `backend/schemas.py` — Pydantic request/response models; no `Any` in the prediction response.
- `backend/model_loader.py` — loads `lr_model.joblib`, `rf_model.joblib`, `model_metadata.json`, `recent_fx.json`; validates feature order; builds the feature vector; raises explicit errors for missing artefacts or features.
- `backend/main.py` — `GET /health`, `GET /metadata`, `POST /predict`; CORS; warning generation from metadata min/max.
- `backend/requirements.txt` — FastAPI, uvicorn, joblib, numpy/pandas as needed.
- `backend/README.md` — `uvicorn main:app --reload`.

API contract:
- Request: `{ "policy_rate": float, "usd_ghs": float, "inflation_lag1": float }`.
- Response: `{ "persistence": float, "linear_regression": float, "random_forest": float, "input_warnings": [string] }`.
- `input_warnings` names the feature and the training range when an input is outside min/max.
- Missing or unusable feature construction returns 422 with a clear message; never zero-fill.

Backend checks:
- [x] `/health` returns `{"status": "ok"}`.
- [x] `/metadata` returns the enriched metadata exactly.
- [x] `/predict` returns all three predictions.
- [x] Out-of-range inputs produce warnings naming the feature and training range.
- [x] Missing artefact/feature produces a clear 422 or startup failure.
- [x] Feature order matches metadata.
- [x] No retraining or external calls.

**Backend implementation (2026-12-06):** `backend/schemas.py`, `backend/model_loader.py`, `backend/main.py`, `backend/prepare_artefacts.py`, `backend/requirements.txt`, `backend/README.md`, `backend/tests/test_api.py`, and `backend/tests/test_model_loader.py` are complete. Backend suite: 10 passed; full repository suite: 33 passed; live `/health`, `/metadata`, and `/predict` verified with uvicorn.

#### 11.2.3 Phase 5B.2 — Frontend scaffold

Detailed scaffold: `FRONTEND.md`. Palette and Tailwind code are supplied by the project owner; do not add palette values before that handoff.

- `frontend/package.json` with only `react`, `react-dom`, `recharts`; dev deps `vite`, `typescript`, `@types/react`, `@types/react-dom`, `@vitejs/plugin-react`.
- `frontend/tsconfig.json` with strict mode.
- `frontend/vite.config.ts`, `frontend/index.html`, `frontend/.env.example`.
- `frontend/src/types.ts` — `PredictionResponse`, `Metadata`, `Warning` types; no `any`.
- `frontend/src/api.ts` — typed `getMetadata()` and `predict()` fetch wrappers.
- `frontend/src/main.tsx`.

#### 11.2.4 Phase 5B.3 — UI components and interaction

Build in dependency order:
- `ModelContextBanner.tsx` — exact model-context sentence from metadata.
- `InputPanel.tsx` — policy-rate slider (metadata min/max, step 0.25), USD/GHS slider (step 0.05), last-month inflation number input (step 0.1, prefilled from metadata).
- `PredictionCards.tsx` — Persistence / Linear Regression / Random Forest, two decimals.
- `WarningBanner.tsx` — yellow banner listing each `input_warnings` string.
- `HistoricalChart.tsx` — Recharts line of `historical_inflation.json`; three prediction points at the next month.
- `InterpretationPanel.tsx` — exact interpretation text from the brief.
- `App.tsx` + `styles.css` — layout, footer with exact source text.
- Debounce predictions by ~300 ms; update on any control change.

#### 11.2.5 Phase 5B.4 — Integration, docs, verification

- [ ] `frontend/README.md` — `npm install && npm run dev`.
- [ ] Root `README.md` — how to run backend + frontend together; state explicitly that no LLM or external AI service is used.
- [ ] `npm run build` succeeds; TypeScript strict check passes.
- [ ] Backend tests cover health, metadata, valid prediction, warnings, and 422 paths.
- [ ] Manual integration check: sliders move, predictions update, chart renders, warnings appear outside training ranges, exact interpretation/footer text present.
- [ ] Audit: no retraining, no invented data, no silent defaults, no LLM references.

#### 11.2.6 Phase 5B definition of done

- [ ] `uvicorn main:app --reload` starts; `/health`, `/metadata`, `/predict` behave as specified.
- [ ] `npm run dev` starts; page loads; sliders work; predictions update; chart renders; warnings appear; interpretation and footer are verbatim.
- [ ] Required files exist and contain real data; missing files were requested, not fabricated.
- [ ] Feature order read from metadata; no silent defaults; no retraining.
- [ ] No LLM, chatbot, or external AI service anywhere.

**Deliverable order:** backend first, then frontend scaffold and components, then `frontend/README.md`, then root `README.md`.

**Effort:** 1–2 weeks, optional; does not block the Phase 6 report.

---

## 12. Phase 6 — Documentation, Demo & Defense (Weeks 11–16)

**Purpose:** Convert the work into graded artefacts: report, demo, slides, and a coherent argument.

**Inputs:** All prior outputs, figures, decision log, data source log.

**Tasks**

### 12.1 Report (10–15 pages)
Write in this exact section order, with these contents:
1. **Introduction** — problem; research question; why it matters to Ghanaian businesses; 2025 disinflation (23.8%→5.4%), cedi appreciation, 1,000 bps cuts.
2. **Data sources** — StatsGH API; BoG + GSS; access method; CC BY 4.0 attribution; CPI availability issue; 2025 FX discrepancy (12.56 vs 15.69); sample period.
3. **Methodology** — pipeline stages; monthly alignment choices; lag rationale; chronological split justification; model choices (LR vs RF; why not XGBoost); metrics.
4. **Results** — metrics table (R², MAE, train vs test); figures; coefficients; importances; persistence baseline comparison.
5. **Discussion** — analytical narrative; linear vs non-linear verdict; practical implications for pricing and import-cost management.
6. **Limitations** — small n; 2025 structural break; omitted variables (global food/fuel prices, fiscal policy); forward-fill bias; predictive not causal; data-source vintage differences.
7. **Conclusion** — one-paragraph answer to the research question.
8. **References** — every data source, API, methodology citation; licence statement.

- [ ] Include a **Data Quality** subsection (missing values, aggregation decisions, FX discrepancy, outliers).
- [ ] Include a **Reproducibility** subsection (run order, requirements, seed).
- [ ] Every figure has a caption + short interpretation.
- [ ] No claim without a supporting artefact.

### 12.2 Demo video (5 minutes)
- [ ] Script: (0:00–0:30) problem + question; (0:30–2:00) terminal run pull→clean→train→evaluate; (2:00–3:30) launch FastAPI + React frontend and change the three inputs; (3:30–4:30) walk through figures + metrics; (4:30–5:00) verdict + limitation.
- [ ] Show actual terminal output (proof of reproducibility) and the live prediction cards/warnings.
- [ ] Keep to 5 minutes; rehearse once before recording.
- [ ] If Phase 5B is not completed, show the Streamlit prototype instead and state the scope decision.

### 12.3 Defense slides
- [ ] Slide 1: title + one-sentence defense.
- [ ] Slide 2: problem + why it matters.
- [ ] Slide 3: data + pipeline diagram.
- [ ] Slide 4: methodology (split, models, metrics).
- [ ] Slide 5–6: results (metrics + key figures).
- [ ] Slide 7: linear vs non-linear verdict.
- [ ] Slide 8: limitations.
- [ ] Slide 9: conclusion + future work.

### 12.4 Defense Q&A prep
- [ ] Why not ARIMA? → univariate; cannot test cross-variable linearity.
- [ ] Small sample valid? → predictive comparison, not causal; limitation stated.
- [ ] 2025 unusual invalidates? → opposite; the break is the experiment.
- [ ] Why RF not XGBoost? → robustness at small n; minimal tuning.
- [ ] More time? → more features, longer sample, VAR, holdout beyond 2025.

### 12.5 Final housekeeping
- [ ] `reports/model_comparison.csv`, figures, report, video, slides all in place.
- [ ] README updated with final run instructions for the pipeline and for Phase 5B (if implemented).
- [ ] `backend/` and `frontend/` run locally if Phase 5B is included; API contract and frontend build checks pass.
- [ ] Decision log and data source log complete, including the 5B.0 contract decision.
- [ ] Quality checklist (Section 23) fully ticked.
- [ ] Submission checklist (Section 24) fully ticked.

**Decisions to record**
- Final narrative verdict and its evidence strength.
- Any scope reductions (e.g., dashboard dropped) with rationale.

**Outputs**
- Final report; demo video; defense slides; updated README; complete logs.

**Exit criteria (gate = submission-ready)**
- All deliverables (Section 3) exist.
- Report contains all 8 sections + data quality + reproducibility.
- Demo shows end-to-end terminal run.
- Quality and submission checklists pass.

**Effort:** 6 weeks including buffer.

---

## 13. Feature Planning (Epics, Stories, Acceptance Criteria)

Priorities: **P0 = blocking/core**, **P1 = required for full marks**, **P2 = enhancement**. Statuses: Pending / In progress / Done / Dropped.

### Epic A — Foundation (Phase 0)
| ID | Feature / Story | Pri | Depends | Acceptance criteria | Status |
|---|---|---|---|---|---|
| F-A1 | Reproducible venv + pinned requirements | P0 | — | `.venv` activates; `pip freeze` saved; README documents activation | Done |
| F-A2 | Canonical folder tree + placeholders | P0 | F-A1 | Tree matches spec; imports resolve | Done |
| F-A3 | Config module as single source of truth | P0 | F-A2 | No hardcoded URLs/paths outside config | Done |
| F-A4 | README with run order + licence note | P1 | F-A2 | A newcomer can run pipeline from README alone | Done |
| F-A5 | Decision log + data source log | P1 | F-A2 | Both files exist with headers and ≥1 entry | Done |

### Epic B — Data Acquisition (Phase 1)
| ID | Feature / Story | Pri | Depends | Acceptance criteria | Status |
|---|---|---|---|---|---|
| F-B1 | Verify StatsGH endpoints from Data Vault | P0 | F-A3 | Exact suffixes recorded with access date | Done |
| F-B2 | Data-pull script with per-dataset error isolation | P0 | F-B1 | One failed endpoint does not abort others; prints status | Done |
| F-B3 | Idempotent raw file writes | P0 | F-B2 | Re-run overwrites, never appends; row counts stable | Done |
| F-B4 | Request logging + rate-limit respect | P1 | F-B2 | Log has timestamp/endpoint/status/rows; no 429s | Done |
| F-B5 | CPI availability decision (A/B/C) | P0 | F-B1 | Path recorded in decision log before Phase 2 | Done |
| F-B6 | Manual GSS CPI extraction (only if Path B) | P0* | F-B5 | Manual CSV matches published figures; source URLs noted | Done (alternative: StatsGH tracker used) |
| F-B7 | Raw schema inspection notebook | P0 | F-B2 | Column names/dates/frequency/missing counts documented | Done (notes file) |
| F-B8 | Data source log (endpoint, URL, date, licence) | P1 | F-B1 | Complete for all datasets used | Done |
| F-B9 | Tests for pull script (mock-friendly) | P2 | F-B2 | Tests cover success, non-200, timeout paths | Pending |

### Epic C — Cleaning & Features (Phase 2)
| ID | Feature / Story | Pri | Depends | Acceptance criteria | Status |
|---|---|---|---|---|---|
| F-C1 | Canonical monthly period index 2021–2025 | P0 | F-B7 | One row per month; no duplicates; sorted | Done |
| F-C2 | FX daily→monthly aggregation (documented) | P0 | F-C1 | Method recorded; values in plausible range | Done |
| F-C3 | Policy-rate forward-fill to monthly | P0 | F-C1 | Gaps filled; limitation documented | Done |
| F-C4 | Inflation alignment + unit check | P0 | F-C1 | Percent units confirmed; matches reference | Done |
| F-C5 | Lag features (inflation_lag1, usd_ghs_lag1, usd_ghs_lag3) | P0 | F-C1 | Hand-checked correctness on 3 rows | Done |
| F-C6 | Deliberate NaN handling + row-loss record | P0 | F-C5 | No modelling NaNs; dropped count recorded | Done |
| F-C7 | Outlier inspection + policy | P1 | F-C4 | Per-variable decision recorded | Done |
| F-C8 | Cleaned dataset export | P0 | F-C1–C6 | `cleaned_data.csv` exists with required columns | Done |
| F-C9 | Cleaned-data validation routine | P0 | F-C8 | Checks row count/range/units/NaNs; prints report | Done |
| F-C10 | Tests for cleaning (lag correctness, no NaNs) | P1 | F-C8 | `tests/test_clean_features.py` passes | Done |
| F-C11 | Optional M2 growth feature | P2 | F-C4 | Aligned monthly; documented; model comparison optional | Pending |
| F-C12 | Policy-rate lag-1 feature (charter-required) | P0 | F-C3 | `policy_rate_lag1` in cleaned data and FEATURES | Done |
| F-C13 | Anti-leakage feature list (exclude current-month policy/FX) | P0 | F-C12 | `config.FEATURES` contains only lags | Done |

### Epic D — Modelling (Phase 3)
| ID | Feature / Story | Pri | Depends | Acceptance criteria | Status |
|---|---|---|---|---|---|
| F-D1 | Chronological split utility | P0 | F-C8 | Train <2024-01-01, test ≥; no overlap; counts printed | Done |
| F-D2 | Linear Regression training + coefficients | P0 | F-D1 | Fitted; R²/MAE; coefficients mapped to names | Done |
| F-D3 | Random Forest training + importances | P0 | F-D1 | Fitted with seed 42; R²/MAE; ranked importances | Done |
| F-D4 | Metrics table export | P0 | F-D2, F-D3 | One row/model; train+test R²/MAE | Done |
| F-D5 | Predictions export (test period) | P0 | F-D2, F-D3 | date, actual, lr_pred, rf_pred; row count matches test | Done |
| F-D6 | Persistence baseline | P1 | F-D1 | Baseline R²/MAE computed and reported | Done |
| F-D7 | Train-vs-test gap analysis | P1 | F-D4 | Gap noted per model; overfitting comment | Done |
| F-D8 | Coefficient/importance interpretation notes | P1 | F-D2, F-D3 | One sentence per coefficient; ranked importance commentary | Done |
| F-D9 | Optional shallow-RF sensitivity check | P2 | F-D3 | Depth-limited variant compared; reported if used | Done |
| F-D10 | Optional model persistence | P2 | F-D2, F-D3 | Models saved under `models/` and reloadable | Done |
| F-D11 | Time-series CV + RF tuning | P1 | F-D1, F-D3 | Expanding-window CV; grid search on train only; results saved | Done |
| F-D12 | OLS diagnostics and multicollinearity checks | P1 | F-D2 | Coefficients, p-values, VIF, condition number, DW recorded | Done |
| F-D13 | Anchored RF extrapolation diagnostic | P2 | F-D3 | Residual-target RF compared; outcome documented | Done |
| F-D14 | Automated modelling tests | P1 | F-D1–D5 | Split, metrics, predictions, coefficients, importances tested | Done |

### Epic E — Evaluation & Visualisation (Phase 4)
| ID | Feature / Story | Pri | Depends | Acceptance criteria | Status |
|---|---|---|---|---|---|
| F-E1 | Figure 1 actual vs predicted | P0 | F-D5 | 3 lines; legend; units; title; saved PNG | Done |
| F-E2 | Figure 2 RF feature importance | P0 | F-D3 | Sorted horizontal bars; saved PNG | Done |
| F-E3 | Figure 3 correlation heatmap | P0 | F-C8 | Annotated; includes target; saved PNG | Done |
| F-E4 | Figure 4 LR residual plot | P1 | F-D5 | Residuals vs predicted; saved PNG | Done |
| F-E5 | Figure 5 context trends (optional) | P2 | F-C8 | Three series over time; saved PNG | Done |
| F-E6 | Figure 6 lagged scatter (optional) | P2 | F-C8 | Inflation vs lagged FX/policy; saved PNG | Done |
| F-E7 | Report-ready chart standards | P0 | F-E1–E3 | All charts pass title/axis/legend/grid/dpi checks | Done |
| F-E8 | Analytical narrative per figure | P0 | F-E1–E6 | What/why/meaning paragraph for each figure | Done |
| F-E9 | Verdict synthesis paragraph | P0 | F-E8 | Explicit linear vs non-linear claim with evidence | Done |
| F-E10 | Evaluation script consumes saved artefacts | P1 | F-D5 | No retraining; deterministic figure output | Done |
| F-E11 | Figure 7 test-error benchmark | P2 | F-D6 | MAE/RMSE bars for persistence, LR, RF; saved PNG | Done |
| F-E12 | Figure manifest and narrative report | P1 | F-E1–E11 | Manifest CSV; captions and narratives recorded | Done |
| F-E13 | Tests for evaluation artefacts and figures | P1 | F-E1–E12 | `tests/test_evaluate.py` passes; manifest and dpi verified | Done |

### Epic F — Streamlit Prototype (Phase 5A)
| ID | Feature / Story | Pri | Depends | Acceptance criteria | Status |
|---|---|---|---|---|---|
| F-F1 | Tool selection + minimal app shell | P2 | F-E1–E3 | App launches locally | Done |
| F-F2 | Date-range filter over three series | P2 | F-F1 | Series update with range | Done |
| F-F3 | Metrics table panel | P2 | F-F1 | Displays both models' R²/MAE | Done |
| F-F4 | Feature-importance panel | P2 | F-F1 | Displays importance chart | Done |
| F-F5 | README run instructions | P2 | F-F1 | Documented launch command | Done |
| F-F6 | Actual-vs-predicted view | P2 | F-F1 | Test predictions and errors visible | Done |
| F-F7 | Dashboard tests and scope report | P2 | F-F1–F-F6 | `tests/test_dashboard.py` passes; report records scope | Done |

### Epic H — React/TypeScript + FastAPI Dashboard (Phase 5B)
| ID | Feature / Story | Pri | Depends | Acceptance criteria | Status |
|---|---|---|---|---|---|
| F-H1 | Contract reconciliation and artefact gate | P0 | F-E13 | Feature order/contract confirmed; metadata enriched; real data files confirmed | Done |
| F-H2 | FastAPI skeleton and artefact loader | P0 | F-H1 | `/health` and `/metadata` work; loader validates artefact files | Done |
| F-H3 | Prediction endpoint and warning logic | P0 | F-H1, F-H2 | Three predictions; range warnings; missing features return 422 | Done |
| F-H4 | React/TypeScript scaffold with strict types | P0 | F-H1 | Vite app builds; typed API wrappers; no `any` | Pending |
| F-H5 | Inputs, prediction cards, and debounce | P0 | F-H3, F-H4 | Three controls update cards within ~300 ms | Pending |
| F-H6 | Historical chart, warnings, interpretation, footer | P0 | F-H5 | Chart renders; warnings appear; exact copy present | Pending |
| F-H7 | Backend tests and frontend build checks | P1 | F-H2–F-H6 | API tests pass; `npm run build` passes | Pending |
| F-H8 | Root/backend/frontend READMEs and no-LLM audit | P1 | F-H7 | Both services documented; no retraining/LLM/invented data | Pending |

### Epic G — Documentation & Delivery (Phase 6)
| ID | Feature / Story | Pri | Depends | Acceptance criteria | Status |
|---|---|---|---|---|---|
| F-G1 | Report sections 1–8 | P0 | Phase 4 | All sections present; 10–15 pages | Pending |
| F-G2 | Data quality subsection | P0 | F-C9 | Missing/aggregation/FX/outliers covered | Pending |
| F-G3 | Reproducibility subsection | P1 | Phase 0–4 | Run order + requirements + seed documented | Pending |
| F-G4 | References + licence/attribution | P0 | F-B8 | All sources cited; CC BY 4.0 noted | Pending |
| F-G5 | Demo video (5 min) | P0 | Phase 4 / F-H7 | Shows terminal pipeline + figures + Phase 5B app if ready | Pending |
| F-G6 | Defense slides (9 slides) | P0 | F-G1 | All slides present; rehearsed | Pending |
| F-G7 | Q&A preparation | P1 | F-G6 | Five core questions answered | Pending |
| F-G8 | Final README + housekeeping | P1 | F-G1 | Instructions current; logs complete | Pending |
| F-G9 | Quality + submission checklists | P0 | all | Every box ticked | Pending |

---

## 14. Data Dictionary & Schema Contracts

### 14.1 Raw schema expectations (confirm exact names from API)
| Dataset | Expected key columns | Frequency | Notes |
|---|---|---|---|
| Policy rate | date/period, rate/value | Per MPC meeting | May include revision flags |
| Interbank FX | date, USD/GHS (bid/ask/mid) | Business days | Choose a consistent column |
| Monthly CPI | date/period, headline y/y | Monthly | May be unavailable → fallback |
| (Optional) M2 | date/period, growth | Monthly | Confirm definition (y/y or m/m) |

### 14.2 Processed schema contract (`cleaned_data.csv`)
| Column | Type | Unit | Nulls allowed | Description |
|---|---|---|---|---|
| `date` | datetime/period | month | No | First day of month convention |
| `inflation_yoy` | float | percentage points | No | Target (headline CPI y/y) |
| `policy_rate` | float | percentage points | No | Forward-filled BoG rate |
| `usd_ghs` | float | GHS per USD | No | Monthly aggregate of daily rate |
| `inflation_lag1` | float | percentage points | No | Prior month inflation |
| `usd_ghs_lag1` | float | GHS per USD | No | Prior month FX |
| `usd_ghs_lag3` | float | GHS per USD | No | FX three months prior |
| `m2_growth` (opt.) | float | percentage points | No if included | Broad money growth |

### 14.3 Predictions schema (`predictions.csv`)
| Column | Type | Description |
|---|---|---|
| `date` | date | Test-period month |
| `actual` | float | Observed inflation |
| `lr_pred` | float | Linear Regression prediction |
| `rf_pred` | float | Random Forest prediction |

### 14.4 Metrics schema (`model_comparison.csv`)
| Column | Type | Description |
|---|---|---|
| `model` | string | "LinearRegression" / "RandomForest" / "Persistence" |
| `r2_test` | float | Test R² |
| `mae_test` | float | Test MAE |
| `r2_train` | float | Train R² |
| `mae_train` | float | Train MAE |

---

## 15. API Contract, Rate Limiting & Failure Handling

- **Base URL:** `https://www.statsgh.com/api/data/<dataset>`
- **Format:** JSON by default; append `?format=csv` for CSV.
- **Auth:** none. **Limit:** 60 requests/min per IP.
- **Licence:** CC BY 4.0 — credit StatsGH and the original source (BoG/GSS).
- **Timeouts:** 30 seconds per request; abort cleanly on timeout.
- **Status handling:** 200 = success; raise with URL + status for anything else; never save error bodies as data.
- **Retries:** optional small retry (e.g., 2 attempts with backoff) for transient 5xx; do not retry 4xx blindly.
- **Idempotency:** overwrite raw files on re-run; never append.
- **Failure isolation:** each dataset pull in its own try/except; continue and report a summary of failures at the end.
- **Rate-limit hygiene:** if looping many endpoints, sleep between calls; stay well under 60/min.
- **Provenance:** log endpoint, full URL, timestamp, status, byte/row count for every request in `reports/data_source_log.md`.

---

## 16. Decision Log (must be maintained)

Create `reports/decision_log.md` and append an entry whenever you choose between alternatives. Template:

```
## <YYYY-MM-DD> — <short decision title>
- Context: <what forced the choice>
- Options considered: <A / B / C>
- Chosen: <option>
- Rationale: <1–3 lines>
- Consequences/limitations: <what this implies later>
- Affects: <files/scripts/report sections>
```

Mandatory decisions to log:
1. Python/venv/tooling choices.
2. Verified API endpoints + access date.
3. CPI path (A/B/C) and why.
4. FX aggregation method (average vs month-end).
5. Policy-rate forward-fill acceptance + limitation.
6. Lag set and rationale.
7. NaN/row-dropping count.
8. Outlier policy.
9. Model hyperparameters + seed.
10. Whether persistence baseline included.
11. "Materially better" threshold for model comparison.
12. Final linear-vs-non-linear verdict + evidence strength.
13. Any scope reduction (e.g., dashboard dropped).

---

## 17. Risk Register (expanded)

| # | Risk | Likelihood | Impact | Early warning sign | Mitigation | Owner phase |
|---|---|---|---|---|---|---|
| R1 | Monthly CPI unavailable | High | Critical | Endpoint 404 / empty / "not yet available" | Path B manual extraction, else Path C pivot | 1 |
| R2 | Endpoint names differ from guide | Medium | Medium | 404 / HTML instead of CSV | Verify Data Vault first; parameterise names | 1 |
| R3 | API rate limit hit | Low | Low | HTTP 429 | Sleep between calls; cache raw pulls | 1 |
| R4 | Saved error page as CSV | Medium | High | Unexpected columns / zero rows | Status check + row-count print | 1 |
| R5 | Units mismatch (decimal vs percent) | Medium | High | Values 0.05 vs 5.4 | Explicit unit check in Phase 2 | 2 |
| R6 | Forward-fill bias in policy rate | Medium | Medium | Model relies on smooth rate | Document; sensitivity check without FF months | 2/3 |
| R7 | Data leakage via current-month features | Medium | High | Suspiciously high R² | Use lags only; verify lag construction | 2 |
| R8 | Small sample (n≈60) | Certain | Medium | Wide metric variance | Report limitation; RF over XGBoost; avoid over-tuning | 3 |
| R9 | RF overfitting | Low | Medium | Large train-test gap | Depth limit; compare train vs test | 3 |
| R10 | LR performs poorly | Medium | Low | Negative/low test R² | Report honestly; discuss omitted variables | 3/4 |
| R11 | 2025 structural break | Certain | Analytical | Sharp regime change in plots | Frame as the experiment, not a defect | 4 |
| R12 | FX source discrepancy (12.56 vs 15.69) | Certain | Low | Validation mismatch | Document; pick one with rationale; report both | 2/6 |
| R13 | Scope creep (dashboard) | Medium | Medium | Report not progressing | Dashboard optional; drop if timeline at risk | 5 |
| R14 | Missing figures/captions at submission | Medium | High | Checklist gaps | Gate checks in Phase 4 and Section 23 | 4/6 |
| R15 | Pipeline only runs in notebook | Medium | High | No terminal run | Enforce scripts-only production logic | 0–4 |
| R16 | Lost work / bad rollback | Low | Medium | No commits | Commit at every gate | all |

---

## 18. Data Validation Reference

| Variable | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Policy rate (end-year, %) | 14.50 | 27.00 | 30.00 | 27.00 | 18.00 |
| USD/GHS (period average) | 5.81 | 8.27 | 11.02 | 14.18 | 12.56 |
| Inflation (Dec, y/y %) | 12.6 | 54.1 | 23.2 | — | 5.4 |
| CPI inflation (annual avg, %) | 10.0 | 31.9 | 39.2 | 22.9 | 14.2 |

**Discrepancy note:** 2025 USD/GHS is reported as 12.56 (World Bank via IndexBox) vs 15.69 (HistorySaid), likely period-average vs end-of-period or vintage differences. Document, do not silently choose.

Use this table to: (a) sanity-check raw pulls, (b) validate monthly aggregation, (c) confirm units before modelling.

---

## 19. Testing Plan

**Philosophy:** small, fast tests that guard the pipeline's correctness — not full coverage.

| Test file | What it verifies | Example assertion (description, not code) |
|---|---|---|
| `tests/test_pull_data.py` | URL construction, status handling, failure isolation | Non-200 raises with URL; one failure doesn't stop others; output row count > 0 |
| `tests/test_clean_features.py` | Lag correctness, no NaNs, monthly uniqueness, units | `lag1` at row t equals value at t−1; no NaNs in modelling columns; dates unique/sorted |
| `tests/test_train_models.py` | Split boundaries, metric presence, coefficients, importances | Train dates < boundary; test ≥; metrics finite; coefficients align with OLS |
| `tests/test_evaluate.py` | Evaluation inputs, figure set, manifest, report quality | 24 test rows; 7 figures exist; ≥150 dpi; manifest matches filenames |
| `tests/test_dashboard.py` | Dashboard data loading, filtering, figures, page render | Cleaned 57 rows; 5 tabs; no AppTest exceptions |
| `backend/tests/test_api.py` | FastAPI health, metadata, prediction, warnings, 422 paths | `/health` ok; predictions finite; missing feature returns 422 |
| `frontend` build check | TypeScript strict and production build | `npm run build` passes; no `any` in prediction response |

**Test conventions:**
- No live network calls in tests (mock the HTTP layer or use a tiny fixture CSV).
- Tests must run in seconds.
- Run `pytest -q` before each phase gate.
- A failing test blocks the gate.

**Manual verification (in addition to tests):**
- Open each output CSV and eyeball head/tail.
- Re-run the full pipeline from scratch in a clean terminal to confirm reproducibility.

---

## 20. Reproducibility Manifest

Document and verify:
- **Language/runtime:** Python version used.
- **Dependencies:** pinned `requirements.txt`.
- **Randomness:** seed `42` in RF and anywhere randomness appears.
- **Run order:** `pull_data.py` → `clean_features.py` → `train_models.py` → `evaluate.py`.
- **Inputs → outputs:** each script's inputs and outputs listed in README + decision log.
- **Data provenance:** endpoint URLs and access dates in `data_source_log.md`.
- **Idempotency:** re-running any stage overwrites deterministically (no append-mode writes).
- **Environment bootstrap:** one documented command sequence from a fresh clone to first figure.
- **Exclusions:** `.venv`, caches, raw data (per Git policy) excluded; regeneration documented.

**Fresh-clone test (do this in Phase 6):** from a clean copy, follow README only and confirm you can regenerate `cleaned_data.csv`, `model_comparison.csv`, and Figure 1.

---

## 21. Git & Version-Control Workflow

- **Commit at every gate** and after any significant working change.
- **Commit message convention:** `phase<N>: <what changed>` (e.g., `phase1: add pull_data with per-endpoint error isolation`).
- **Never commit:** `.venv/`, `__pycache__/`, `.ipynb_checkpoints/`, secrets, and (by policy) raw data if large/licence-sensitive.
- **Do commit:** `src/`, `notebooks/` (cleaned outputs), `reports/` (text/tables/figures as appropriate), `requirements.txt`, `README.md`, decision/source logs, `ROADMAP.md`, `GUIDELINES.md`.
- **Tags (optional):** tag `v0.1` at Phase 2 gate, `v0.2` at Phase 3, `v1.0` at submission.
- **Branching:** simple trunk-based work is fine; use a branch only for risky experiments.
- **Rollback discipline:** if a script breaks the pipeline, revert to the last green commit rather than debugging forward blindly.

---

## 22. Weekly Cadence, Timeline & Buffer Policy

### 22.1 Suggested weekly cadence
- **Start of week:** review phase checklist; pick 3–5 tasks; confirm dependencies met.
- **Mid-week:** checkpoint — does the current task still serve the research question? Any blocker?
- **End of week:** tick tasks; update decision log; run `pytest -q`; commit; note next week's first task.

### 22.2 Six-month timeline (high level)
| Month | Focus | Key deliverable | Gate |
|---|---|---|---|
| 1 | Foundation & data | Verify endpoints; pull_data.py; raw CSVs; schema notes | Phase 1 gate |
| 2 | Cleaning & modelling | cleaned_data.csv; train_models.py; initial metrics | Phase 2/3 gates |
| 3 | Descriptive dashboard | Trend charts, heatmap, actual-vs-predicted v1 | Phase 4 partial |
| 4 | Predictive analysis | Importances, coefficients, narrative draft | Phase 4 gate |
| 5 | Polish & testing | Optional dashboard, peer feedback, figure polish | Phase 5 (optional) |
| 6 | Documentation & defense | Report, video, slides; 2-week buffer | Phase 6 gate |

### 22.3 Buffer policy
- Reserve the final **2 weeks** of Month 6 as buffer.
- Buffer is for: API changes, data-quality surprises, software issues, recording retakes.
- Do not spend buffer on optional features; protect submission.
- If a phase slips, cut optional scope first (Phase 5, extra figures), never core deliverables.

### 22.4 Peer review checkpoints
- After Phase 4: ask 2–3 classmates to read figures + captions without explanation. If they cannot state the finding, the captions need work.
- Before submission: have one person follow README from scratch.

---

## 23. Quality Checklist (pre-submission)

- [ ] `data/raw/` contains original API output, unmodified.
- [ ] `data/processed/cleaned_data.csv` has no missing values in modelling columns.
- [ ] All units are percentage points where applicable (no decimal/percent mix).
- [ ] Train/test split is chronological, not random; identical across models.
- [ ] Both models trained on the same features and same split.
- [ ] R² and MAE reported for both models on the test set (train metrics too).
- [ ] Persistence baseline reported (recommended).
- [ ] Three required figures exist in `reports/figures/` and each has a caption.
- [ ] Every figure has a title, labelled axes with units, and a legend where needed.
- [ ] Analytical narrative exists for every figure (what/why/meaning).
- [ ] Report has a data quality section (missing, aggregation, FX discrepancy, outliers).
- [ ] Report has a limitations section (sample size, structural break, omitted variables).
- [ ] Every data source cited with licence (CC BY 4.0; StatsGH + BoG/GSS).
- [ ] Decision log complete for all mandatory decisions, including the Phase 5B feature-contract decision.
- [ ] Pipeline runs end-to-end from the terminal without opening a notebook.
- [ ] `pytest -q` passes and the Phase 5B backend/API tests pass (if implemented).
- [ ] Phase 5B frontend `npm run build` passes with TypeScript strict mode (if implemented).
- [ ] Phase 5B loads saved models only; no retraining, no LLM, no invented data, no silent defaults.
- [ ] README lets a fresh user reproduce the pipeline and, if implemented, run backend + frontend together.
- [ ] Demo video (5 min) shows the pipeline running.
- [ ] Defense slides complete and rehearsed.
- [ ] One-sentence defense memorised.

---

## 24. Submission Checklist

- [ ] `src/` contains `config.py`, `pull_data.py`, `clean_features.py`, `train_models.py`, `evaluate.py`, `dashboard.py`, `utils.py`.
- [ ] `data/processed/cleaned_data.csv` and `data/processed/predictions.csv` present.
- [ ] `reports/model_comparison.csv`, `reports/coefficients.csv`, `reports/importances.csv` present.
- [ ] `reports/figures/fig1…fig3` (plus optional extras) present.
- [ ] Phase 5B `backend/` and `frontend/` present, with `frontend/.env.example` and local run instructions (if implemented).
- [ ] `reports/final_report.pdf` (or docx) present, 10–15 pages.
- [ ] `reports/demo_video.mp4` present, ~5 minutes.
- [ ] `reports/defense_slides.pdf` present.
- [ ] `reports/decision_log.md` and `reports/data_source_log.md` present.
- [ ] `README.md` current with run instructions + attribution.
- [ ] `requirements.txt` pinned.
- [ ] `.gitignore` excludes venv/caches/raw data.
- [ ] Project zipped/organised per lecturer's submission instructions (confirm format).

---

## 25. Defense Preparation

**Memorise the one-sentence defense:**
> "I built a reproducible BI pipeline on real Bank of Ghana data to test whether inflation's response to policy rate and exchange rate movements during Ghana's 2025 disinflation was linear or non-linear, and I used the comparison between Linear Regression and Random Forest as evidence, not as a model beauty contest."

**Anticipated questions and answer skeletons:**
1. **Why not ARIMA?** ARIMA is univariate and models a series over time; it cannot answer whether the cross-variable relationship is linear or non-linear. My question is explicitly about transmission between three variables.
2. **Your sample is small — is this valid?** I do not claim causal inference or generalisability. I compare out-of-sample predictive performance on a fixed chronological split; that comparison is valid with small n, and I state the limitation.
3. **2025 was unusual — doesn't that invalidate the model?** The opposite. The structural break is what makes the linear-vs-non-linear test informative: a linear model fit on 2021–2023 may fail on 2025, and that failure is itself the finding.
4. **Why Random Forest and not XGBoost?** At n≈60, XGBoost overfits and needs tuning; Random Forest is robust and near-tuning-free. Choosing the robust model is a deliberate methodological decision.
5. **What would you do with more time?** Add global food and fuel prices, extend the sample, test a VAR, and validate on a holdout beyond 2025.
6. **How do you know the lag structure is right?** I used economically motivated lags (1 and 3 months) and kept current-month values out to avoid leakage; sensitivity to lag choice is a stated limitation.

---

## 26. Glossary

- **CPI** — Consumer Price Index; headline inflation is its year-on-year percentage change.
- **Policy rate** — BoG's Monetary Policy Committee rate; constant between meetings.
- **USD/GHS** — Ghana cedis per US dollar; higher = cedi depreciation.
- **Pass-through** — degree and speed at which exchange-rate changes affect domestic prices.
- **R²** — proportion of target variance explained; can be negative out-of-sample.
- **MAE** — mean absolute error in percentage points; lower is better.
- **Persistence baseline** — naive forecast that next month equals last month.
- **Chronological split** — train on past, test on future; prevents leakage.
- **Data leakage** — using information unavailable at prediction time (e.g., current-month FX).
- **Structural break** — a regime change that alters underlying relationships (e.g., 2025 disinflation).
- **Feature importance** — RF's relative reliance on each input.
- **Multicollinearity** — high correlation among predictors, complicating coefficient interpretation.
- **Forward-fill** — carrying the last known value forward across months until a new observation.

---

## 27. Appendices

### Appendix A — Data source log template (`reports/data_source_log.md`)
```
## <Dataset name>
- Endpoint suffix: <verified>
- Full URL: <url>
- Accessed: <YYYY-MM-DD>
- Frequency: <daily/monthly/per-meeting>
- Source institution: <BoG / GSS>
- Licence: CC BY 4.0 (credit StatsGH + <source>)
- Local file: data/raw/<name>.csv
- Rows / columns: <n> / <cols>
- Notes: <availability warnings, revisions>
```

### Appendix B — Phase-gate sign-off template (append to decision log)
```
## Gate <N> sign-off — <date>
- [ ] All tasks complete
- [ ] Outputs exist and verified
- [ ] Decisions logged
- Next phase first task: <...>
```

### Appendix C — Open questions to resolve during execution
- [ ] Are the exact StatsGH endpoint suffixes as assumed? (resolve in Phase 1)
- [ ] Is monthly CPI actually available, or must we use Path B/C? (Phase 1)
- [ ] Which USD/GHS column (bid/ask/mid) is most consistent? (Phase 1–2)
- [ ] Does policy rate need revision handling (e.g., corrected releases)? (Phase 2)
- [ ] Should M2 growth be included or left optional? (Phase 2)
- [x] What MAE difference counts as "materially better" for the verdict? (Phase 4) — resolved: at least 1.0 pp MAE or 20% relative MAE; recorded in `reports/phase4_evaluation_report.md`.
- [ ] Is the optional dashboard worth the time given report progress? (Phase 5)

### Appendix D — Report figure caption template
```
Figure N — <what the chart shows>.
<One sentence on what to notice>. <One sentence on why it looks that way>.
<One sentence on what it implies for the linear-vs-non-linear question>.
```

### Appendix E — Verdict statement template
```
The evidence is <consistent with linear transmission | suggestive of non-linear transmission>
because <RF reduced test MAE by X pp relative to LR / the two models' test MAE were within Y pp>.
This implies <simple rules are adequate for budgeting | simple proportional rules may mislead pricing decisions>,
with the caveat that <small sample and structural break limit generalisation>.
```

---

**End of roadmap.** Execute phase by phase, tick every box, log every decision, and stop at every gate. When stuck, re-read the current phase — the answer is almost always there, not in a new library or a new model.
