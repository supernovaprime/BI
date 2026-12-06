from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from main import app  # noqa: E402


def test_health_reports_ok() -> None:
    with TestClient(app) as client:
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_metadata_exposes_verified_feature_contract() -> None:
    with TestClient(app) as client:
        response = client.get("/metadata")
    assert response.status_code == 200
    metadata = response.json()
    assert metadata["features"] == [
        "policy_rate_lag1",
        "usd_ghs_lag1",
        "usd_ghs_lag3",
        "inflation_lag1",
    ]
    assert metadata["feature_mapping"]["usd_ghs_lag3"] == {
        "source": "recent_fx",
        "index": -3,
    }
    assert "linear_regression" in metadata["test_metrics"]
    assert "random_forest" in metadata["test_metrics"]
    assert "persistence" in metadata["test_metrics"]


def test_predict_returns_three_finite_predictions() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/predict",
            json={
                "policy_rate": 20.0,
                "usd_ghs": 10.0,
                "inflation_lag1": 20.0,
            },
        )
    assert response.status_code == 200
    payload = response.json()
    assert payload["persistence"] == 20.0
    assert isinstance(payload["linear_regression"], float)
    assert isinstance(payload["random_forest"], float)
    assert payload["input_warnings"] == []


def test_predict_persistence_uses_last_month_inflation() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/predict",
            json={
                "policy_rate": 18.0,
                "usd_ghs": 11.27835,
                "inflation_lag1": 5.4,
            },
        )
    assert response.status_code == 200
    payload = response.json()
    assert payload["persistence"] == 5.4
    assert any("inflation_lag1" in warning for warning in payload["input_warnings"])


def test_predict_warns_for_out_of_range_input() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/predict",
            json={
                "policy_rate": 100.0,
                "usd_ghs": 10.0,
                "inflation_lag1": 20.0,
            },
        )
    assert response.status_code == 200
    warnings = response.json()["input_warnings"]
    assert any("policy_rate_lag1" in warning for warning in warnings)
    assert any("[13.50, 30.00]" in warning for warning in warnings)


def test_predict_rejects_malformed_request() -> None:
    with TestClient(app) as client:
        missing = client.post("/predict", json={"policy_rate": 18.0})
        negative_fx = client.post(
            "/predict",
            json={
                "policy_rate": 18.0,
                "usd_ghs": 0.0,
                "inflation_lag1": 5.4,
            },
        )
    assert missing.status_code == 422
    assert negative_fx.status_code == 422


def test_cors_allows_vite_origin() -> None:
    with TestClient(app) as client:
        response = client.options(
            "/predict",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "POST",
            },
        )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
