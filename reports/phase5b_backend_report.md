# Phase 5B backend report — FastAPI model service

**Status:** Complete. React/TypeScript frontend intentionally deferred to the final implementation step.
**Date:** 2026-12-06
**Scope:** Serve the verified Phase 3 models; no retraining, no new models, no LLM, no invented data.

## What was built

| File | Purpose |
|---|---|
| `backend/prepare_artefacts.py` | Enriches `models/model_metadata.json` with test metrics, feature ranges, latest observations, UI inputs, and the feature mapping; writes `models/recent_fx.json` and `frontend/public/historical_inflation.json` from verified cleaned data. |
| `backend/schemas.py` | Pydantic request/response models. |
| `backend/model_loader.py` | Loads either brief or pipeline artefact names, validates metadata and model feature order, constructs the exact four-feature vector, and generates range warnings. |
| `backend/main.py` | `GET /health`, `GET /metadata`, `POST /predict`; CORS for ports 5173 and 3000; startup fails if required artefacts are missing or malformed. |
| `backend/requirements.txt` | Pinned API dependencies. |
| `backend/README.md` | Run instructions and API contract. |
| `backend/tests/test_api.py`, `backend/tests/test_model_loader.py` | Endpoint, CORS, validation, warning, missing-artefact, and no-silent-fill tests. |

## Feature contract

The saved models use four features in this order:

1. `policy_rate_lag1`
2. `usd_ghs_lag1`
3. `usd_ghs_lag3`
4. `inflation_lag1`

The API accepts three controls and maps them explicitly:

| API input | Model feature | Source |
|---|---|---|
| `policy_rate` | `policy_rate_lag1` | request |
| `usd_ghs` | `usd_ghs_lag1` | request |
| — | `usd_ghs_lag3` | `recent_fx[-3]` (`T-2`) |
| `inflation_lag1` | `inflation_lag1` | request |

The mapping is exposed by `/metadata` and validated against `feature_names_in_` for both models. The loader does not zero-fill or silently infer values.

## Verification

- Backend tests: **10 passed**.
- Full repository suite: **33 passed**.
- Live uvicorn check: `/health` returned `{"status":"ok"}`; `/metadata` returned the enriched contract; `/predict` returned persistence 5.4, Linear Regression ≈8.348, Random Forest 22.268 for the latest inputs, with a warning that `inflation_lag1 = 5.40` is below the training minimum of 6.40.
- No retraining or external API calls occur at request time.

## Known limitations

- The latest inflation value (5.4%) is below the training range for `inflation_lag1` (6.4–52.1), so the default request legitimately produces an extrapolation warning.
- `models/` is gitignored; `backend/prepare_artefacts.py` must be run locally after Phase 2/3 outputs exist.
- `frontend/public/historical_inflation.json` is deferred with the frontend work; the preparation script will generate it when frontend scaffolding starts.
- The React/TypeScript UI is not implemented yet; the Streamlit prototype remains available as Phase 5A.
