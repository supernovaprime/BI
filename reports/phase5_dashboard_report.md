# Phase 5A — Streamlit Dashboard Prototype Report

**Date:** 2026-11-30  
**Status:** Phase 5A gate passed — the Streamlit prototype launches locally, reads saved Phase 3 artefacts, and does not replace or retrain the core pipeline.  
**Tool:** Streamlit 1.67.0  
**Entry point:** `src/dashboard.py`  
**Target implementation:** Phase 5B React/TypeScript + FastAPI is planned in `ROADMAP.md`; it is **not implemented yet** and is blocked on the 5B.0 contract/artefact gate.

---

## 1. Tool choice

**Chosen:** Streamlit.

**Why:** it is the shortest path from the existing pandas/matplotlib artefacts to a local interactive BI page. It needs no front-end code, no database, and no deployment, which matches the roadmap’s deliberately small Phase 5 scope. Panel was the alternative; Streamlit was preferred because the project already uses Python data frames and Matplotlib, and the dashboard can be verified with Streamlit’s built-in `AppTest`.

**Deliberately excluded:** authentication, a database, user accounts, deployment, write-back, model retraining, and custom UI polish.

---

## 2. Dashboard components

| Component | Implementation | Purpose |
|---|---|---|
| Date-range selector | `st.sidebar.date_input` over 2021-04 to 2025-12 | Filters the macro trends and the downloadable selected data |
| KPI cards | Latest inflation, policy rate, USD/GHS, best test MAE | Gives an immediate snapshot of the selected range |
| Macro trends | Matplotlib twin-axis line chart | Shows inflation, policy rate, and USD/GHS together; shades the 2024–2025 test period |
| Model comparison | Grouped MAE/RMSE bars plus metric table | Compares persistence, Linear Regression, and Random Forest |
| Feature importance | Two-panel impurity and test-permutation chart | Shows why the forest relies on persistence and why held-out FX/policy effects are small |
| Test predictions | Actual vs LR vs RF, optional persistence line | Makes the 2025 extrapolation failure visible |
| Prediction table | Month, actual, predictions, LR/RF errors | Supports inspection and export |
| Data & notes | Method, data caveats, downloads, run instruction | Keeps the dashboard honest about scope and limitations |

**Tables:** rendered as styled HTML rather than `st.dataframe`, so the dashboard does not require Arrow serialisation for its tables. The interactive charts use Matplotlib; no chart depends on a network call.

---

## 3. Data flow and guardrails

```
data/processed/cleaned_data.csv ─┐
data/processed/predictions.csv  ├─→ src/dashboard.py ─→ browser
reports/model_comparison.csv    │
reports/importances.csv         ┘
```

- The dashboard reads only saved artefacts from Phase 2/3.
- It does **not** call the network, retrain, re-split, or tune.
- If an input is missing, the page stops with a clear error instead of rendering partial results.
- The verdict shown in the dashboard matches `reports/phase4_evaluation_report.md`: no material non-linear advantage; persistence is the strongest benchmark.

---

## 4. Verification

- `streamlit run src/dashboard.py --server.headless true` starts the server and `/_stcore/health` returns `ok`.
- `streamlit.testing.v1.AppTest` executes the full page with **no exceptions and no error elements**.
- The rendered page contains the expected title, five tabs, and the four KPI cards.
- `tests/test_dashboard.py` covers data loading, date filtering, latest values, figure construction, a full page-render smoke test, and date-filter KPI updates (6 tests). Full suite: **23 passed**.
- The dashboard does not modify any pipeline output.

---

## 5. How to run

From the project root:

```bash
.venv/bin/streamlit run src/dashboard.py
```

Then open the local URL printed by Streamlit (normally `http://localhost:8501`). Stop the server with `Ctrl+C`.

---

## 6. Scope boundary and limitations

- Local demonstration only; no deployment or authentication.
- The date selector filters the macro trends and selected-data export; the model-comparison and prediction tabs intentionally show the complete fixed test period so metrics stay comparable.
- Charts are static Matplotlib renders inside an interactive page; this is sufficient for the BI artefact and avoids adding a second charting stack.
- The dashboard is an optional delivery layer, not a replacement for the report, figures, or reproducible pipeline.

---

## 7. Phase 5 gate sign-off

- [x] Tool chosen and justified — Streamlit.
- [x] Date-range selector implemented.
- [x] Three macro series shown for the selected range.
- [x] Model comparison metrics table shown.
- [x] RF feature-importance chart shown.
- [x] Actual-vs-predicted test view included.
- [x] README “How to run” note added.
- [x] Scope kept minimal; no auth, database, or deployment.
- [x] Dashboard launches locally and renders all required elements.
- [x] Core pipeline unchanged.
