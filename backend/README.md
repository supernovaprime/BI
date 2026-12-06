# Phase 5B backend

FastAPI service for the verified Phase 3 models. It does **not** retrain or fit
new models; it loads the saved four-feature artefacts and exposes their
predictions.

## Artefacts

Required local files:

- `models/model_metadata.json` — enriched by `prepare_artefacts.py`
- `models/recent_fx.json` — last four monthly USD/GHS values, oldest to newest
- `models/linear_regression.joblib` or `models/lr_model.joblib`
- `models/random_forest.joblib` or `models/rf_model.joblib`

The loader checks the brief filenames first and falls back to the pipeline
filenames. `models/` is gitignored, so run the preparation script locally after
Phase 2/3 artefacts exist:

```bash
python backend/prepare_artefacts.py
```

This reads `data/processed/cleaned_data.csv` and `reports/model_comparison.csv`,
adds test metrics, training ranges, latest observations, and the UI mapping to
the metadata, and writes the two JSON data files. It never invents values.

## Feature contract

The saved models use four lag-only features in this exact order:

1. `policy_rate_lag1`
2. `usd_ghs_lag1`
3. `usd_ghs_lag3`
4. `inflation_lag1`

The API accepts three user inputs and maps them without silently changing the
model:

| API input | Model feature | Source |
|---|---|---|
| `policy_rate` | `policy_rate_lag1` | request |
| `usd_ghs` | `usd_ghs_lag1` | request |
| — | `usd_ghs_lag3` | `recent_fx[-3]` (`T-2`) |
| `inflation_lag1` | `inflation_lag1` | request |

This is a deliberate adaptation to the saved four-feature models, not a
five-feature retraining exercise. The deviation is recorded in
`reports/decision_log.md` and exposed by `GET /metadata`.

## Run

From `backend/`:

```bash
../.venv/bin/uvicorn main:app --reload --port 8000
```

Open `http://localhost:8000/docs` for the generated API documentation.

## Endpoints

### `GET /health`

```json
{"status": "ok"}
```

### `GET /metadata`

Returns the enriched metadata, including the exact feature order, test metrics,
feature ranges, UI input definitions, latest observation, and feature mapping.

### `POST /predict`

Request:

```json
{
  "policy_rate": 18.0,
  "usd_ghs": 11.27835,
  "inflation_lag1": 5.4
}
```

Response:

```json
{
  "persistence": 5.4,
  "linear_regression": 8.3482353,
  "random_forest": 22.268,
  "input_warnings": [
    "inflation_lag1 = 5.40 is outside the training range [6.40, 52.10]."
  ]
}
```

`input_warnings` is empty only when every mapped feature is inside its recorded
training range. Warnings never block a prediction; they identify extrapolation
risk.

## Tests

From the repository root:

```bash
.venv/bin/python -m pytest backend/tests -q
```
