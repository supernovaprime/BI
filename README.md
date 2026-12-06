# Ghana Macro-Financial Transmission BI Dashboard

A reproducible Business Intelligence pipeline on real, publicly available Ghanaian macroeconomic data, testing whether the transmission relationship between monetary policy instruments, exchange rate movements, and inflation is predominantly **linear** or **non-linear**.

## Research question

Can simple, interpretable machine-learning models capture the relationship between the Bank of Ghana policy rate, USD/GHS exchange rate movements, and headline CPI inflation in a small open economy undergoing rapid stabilization — and does the relationship appear linear or non-linear?

## Approach

Two models are trained and compared on a **chronological** split:

| Model | Role | Implementation |
|---|---|---|
| Linear Regression | Interpretable baseline | `sklearn.linear_model.LinearRegression` |
| Random Forest | Non-linear benchmark | `sklearn.ensemble.RandomForestRegressor(n_estimators=100, random_state=42)` |

- **Train:** January 2021 – December 2023
- **Test:** January 2024 – December 2025
- **Metrics:** R² and MAE (test), plus LR coefficients and RF feature importances

The comparison itself is the analytical product. Both outcomes — linear adequacy or non-linear transmission — are valid findings.

## Data

- **Policy rate:** [StatsGH Data API](https://www.statsgh.com/api/data/) (`policy-rate`), original Bank of Ghana.
- **Monthly CPI inflation:** StatsGH `cpi-inflation-monthly` endpoint is currently empty; the monthly series is taken from the [StatsGH CPI tracker](https://www.statsgh.com/trackers/cpi) (`imf_cpi_m`; GSS index via IMF). The annual StatsGH series is retained for validation only.
- **USD/GHS exchange rate:** StatsGH `bog-fx-rates` stores only the latest 20 business days, so the model uses the [Bank of Ghana historical interbank FX table](https://www.bog.gov.gh/treasury-and-the-markets/historical-interbank-fx-rates/) (USDGHS mid rate).
- **Licence:** StatsGH compilation is CC BY 4.0 (credit StatsGH + original source); original publisher terms also apply.
- **Raw data policy:** files in `data/raw/` are the original API/page output and are **never modified**.

Reference period: 2021–2025, monthly frequency (~60 observations before lag-induced row loss).

Provenance and data-quality findings: `reports/data_source_log.md`, `reports/phase1_data_inspection.md`, and `reports/request_log.csv`.

## Project structure

```
.
├── data/
│   ├── raw/            # original API output (never modified)
│   ├── interim/        # partially cleaned data (optional)
│   └── processed/      # modelling-ready datasets
├── notebooks/          # exploration only (01–04)
├── src/                # production pipeline
│   ├── config.py
│   ├── pull_data.py
│   ├── clean_features.py
│   ├── train_models.py
│   ├── evaluate.py
│   ├── dashboard.py
│   └── utils.py
├── models/             # saved model files (optional; local, gitignored)
├── backend/            # FastAPI model service + artefact preparation
├── frontend/           # React/TypeScript frontend (planned)
├── reports/
│   ├── figures/        # report figures
│   └── model_comparison.csv
├── tests/              # pipeline tests
├── requirements.txt
└── README.md
```

## Setup

```bash
# from the repository root
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -r backend/requirements.txt   # Phase 5B API
```

## Running the pipeline

Run stages in order from the repository root:

```bash
python src/pull_data.py        # fetch raw data from StatsGH into data/raw/
python src/clean_features.py   # build data/processed/cleaned_data.csv
python src/train_models.py     # train both models, write metrics/predictions
python src/evaluate.py         # generate figures and final evaluation
```

The final pipeline runs end-to-end from the terminal without opening a notebook.

## Dashboard

### Phase 5A — Streamlit prototype (complete)

The Streamlit prototype reads the saved Phase 3 artefacts; it does not retrain models.

```bash
.venv/bin/streamlit run src/dashboard.py
```

Then open the local URL printed by Streamlit (normally `http://localhost:8501`). It provides a date-range selector, macro trends, model comparison, RF importance, test predictions, downloadable data, and method/limitations notes.

### Phase 5B — FastAPI model service (backend complete; frontend pending)

The saved Phase 3 models are now served by a thin FastAPI backend. It loads the four-feature artefacts, validates feature order from `models/model_metadata.json`, maps the three UI inputs, derives `usd_ghs_lag3` from `models/recent_fx.json`, and returns persistence, Linear Regression, and Random Forest predictions with range warnings. It does not retrain models, call an LLM, invent data, or silently fill missing features.

Prepare the local artefacts after Phase 2/3 outputs exist:

```bash
python backend/prepare_artefacts.py
```

Run the API from `backend/`:

```bash
../.venv/bin/uvicorn main:app --reload --port 8000
```

Endpoints: `GET /health`, `GET /metadata`, `POST /predict`. See `backend/README.md` for the request/response contract and tests.

The React/TypeScript frontend is intentionally the **last** implementation step and has **not** been started. No frontend source or scaffold exists yet; implementation will wait for an agreed frontend scaffold spec. When that work begins, `backend/prepare_artefacts.py` will also generate `frontend/public/historical_inflation.json` from the verified cleaned data.

Planned layout:

```text
backend/   main.py, schemas.py, model_loader.py, prepare_artefacts.py,
           requirements.txt, README.md
frontend/  package.json, tsconfig.json, vite.config.ts, index.html, .env.example
           public/historical_inflation.json
           src/{main.tsx, App.tsx, api.ts, types.ts, styles.css, components/*}
```

## Tests

```bash
pytest -q                    # full suite, including backend
pytest backend/tests -q      # API and loader tests only
```

## Documentation

- `GUIDELINES.md` — code-free implementation guide (phase-by-phase)
- `FRONTEND.md` — Phase 5B frontend scaffold specification and handoff checklist
- `ROADMAP.md` — verbose execution roadmap, feature backlog, gates, and checklists
- `Project_Documentation.odt` — project charter
- `reports/decision_log.md` — record of methodological decisions
- `reports/data_source_log.md` — API provenance and access record
- `reports/phase1_data_inspection.md`, `reports/phase2_cleaning_report.md`, `reports/phase3_model_report.md`, `reports/phase4_evaluation_report.md`, `reports/phase5_dashboard_report.md`, `reports/phase5b_backend_report.md` — phase-level validation, results, analytical narrative, dashboard scope, and backend service contract
- `reports/figures/` — seven report-ready 200-dpi figures; `reports/phase4_figure_manifest.csv` lists them

## Status

Phase 0 (environment and scaffold) complete. Phase 1 (data acquisition) complete: policy rate, monthly CPI, and USD/GHS raw data obtained and documented. Phase 2 (cleaning and feature engineering) complete: `data/processed/cleaned_data.csv` has 57 monthly rows (2021-04 to 2025-12), no missing modelling values, and lag-only model features. Phase 3 (model training) complete: chronological train/test split, Linear Regression, Random Forest, persistence baseline, expanding-window CV, RF tuning, OLS diagnostics, sensitivity variants, and reproducible artefacts. On the holdout, Linear Regression (R² 0.720, MAE 2.684) beat the default Random Forest (R² -0.612, MAE 6.079), but persistence remained strongest (R² 0.932, MAE 1.267). Phase 4 (evaluation and visualisation) complete: seven 200-dpi figures, a figure manifest, and a full analytical narrative. The evidence does not support a material non-linear advantage in this sample; the linear model is the better of the two specified models, but persistence is the strongest benchmark. Phase 5A (Streamlit prototype) complete: a local dashboard consumes the saved artefacts and exposes the macro trends, model comparison, feature importance, test predictions, and data downloads. Phase 5B backend complete: FastAPI serves `/health`, `/metadata`, and `/predict` from the saved four-feature models, with metadata-driven feature mapping, range warnings, and backend tests; the React/TypeScript frontend remains the final implementation step. Next: build and verify the frontend, then Phase 6 (report, demo, and defense).
