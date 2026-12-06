from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

BACKEND_DIR = Path(__file__).resolve().parent
ROOT = BACKEND_DIR.parent
MODELS_DIR = ROOT / "models"
REPORTS_DIR = ROOT / "reports"
PROCESSED_DIR = ROOT / "data" / "processed"
FRONTEND_PUBLIC = ROOT / "frontend" / "public"


def read_json(path: Path) -> dict:
    if not path.exists():
        raise FileNotFoundError(f"Missing required file: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def load_comparison() -> dict[str, dict[str, float]]:
    path = REPORTS_DIR / "model_comparison.csv"
    if not path.exists():
        raise FileNotFoundError(f"Missing required file: {path}")
    frame = pd.read_csv(path).set_index("model")
    result: dict[str, dict[str, float]] = {}
    for source, target in [
        ("persistence", "persistence"),
        ("linear_regression", "linear_regression"),
        ("random_forest_default", "random_forest"),
    ]:
        row = frame.loc[source]
        result[target] = {
            "r2_test": float(row["r2_test"]),
            "mae_test": float(row["mae_test"]),
            "rmse_test": float(row["rmse_test"]),
        }
    return result


def feature_mapping(features: list[str]) -> dict[str, dict[str, object]]:
    expected = {
        "policy_rate_lag1",
        "usd_ghs_lag1",
        "usd_ghs_lag3",
        "inflation_lag1",
    }
    if set(features) != expected:
        raise ValueError(
            "This preparation script supports the verified four-feature models only. "
            f"Found: {features}"
        )
    return {
        "policy_rate_lag1": {"source": "request", "input": "policy_rate"},
        "usd_ghs_lag1": {"source": "request", "input": "usd_ghs"},
        "usd_ghs_lag3": {"source": "recent_fx", "index": -3},
        "inflation_lag1": {"source": "request", "input": "inflation_lag1"},
    }


def main() -> None:
    metadata_path = MODELS_DIR / "model_metadata.json"
    metadata = read_json(metadata_path)
    features = metadata.get("features")
    if not isinstance(features, list) or not all(isinstance(x, str) for x in features):
        raise ValueError("model_metadata.json is missing a valid feature list")

    cleaned = pd.read_csv(PROCESSED_DIR / "cleaned_data.csv", parse_dates=["date"])
    if cleaned.empty:
        raise ValueError("cleaned_data.csv is empty")

    missing_features = [name for name in features if name not in cleaned.columns]
    if missing_features:
        raise ValueError(f"cleaned_data.csv is missing features: {missing_features}")

    latest = cleaned.sort_values("date").iloc[-1]
    recent_fx = [float(value) for value in cleaned.sort_values("date")["usd_ghs"].tail(4)]
    if len(recent_fx) != 4:
        raise ValueError("Expected at least four monthly USD/GHS observations")

    ranges = {}
    for name in features:
        series = cleaned[name]
        ranges[name] = {
            "min": float(series.min()),
            "max": float(series.max()),
            "latest": float(latest[name]),
        }

    mapping = feature_mapping(features)
    ui_inputs = {
        "policy_rate": {
            "feature": "policy_rate_lag1",
            "min": ranges["policy_rate_lag1"]["min"],
            "max": ranges["policy_rate_lag1"]["max"],
            "step": 0.25,
            "default": float(latest["policy_rate"]),
            "label": "Policy rate",
            "unit": "%",
        },
        "usd_ghs": {
            "feature": "usd_ghs_lag1",
            "min": ranges["usd_ghs_lag1"]["min"],
            "max": ranges["usd_ghs_lag1"]["max"],
            "step": 0.05,
            "default": float(latest["usd_ghs"]),
            "label": "USD/GHS exchange rate",
            "unit": "GHS per USD",
        },
        "inflation_lag1": {
            "feature": "inflation_lag1",
            "min": ranges["inflation_lag1"]["min"],
            "max": ranges["inflation_lag1"]["max"],
            "step": 0.1,
            "default": float(latest["inflation_yoy"]),
            "label": "Last month's inflation",
            "unit": "%",
        },
    }

    metadata.update(
        {
            "features": features,
            "feature_mapping": mapping,
            "feature_ranges": ranges,
            "ui_inputs": ui_inputs,
            "test_metrics": load_comparison(),
            "latest_observation": {
                "date": latest["date"].strftime("%Y-%m-%d"),
                "policy_rate": float(latest["policy_rate"]),
                "usd_ghs": float(latest["usd_ghs"]),
                "inflation_lag1": float(latest["inflation_yoy"]),
            },
            "recent_fx_file": "models/recent_fx.json",
            "historical_inflation_file": "frontend/public/historical_inflation.json",
            "persistence_rule": "prediction = request.inflation_lag1",
            "api_contract_note": (
                "The saved models use four features. The three UI controls map to "
                "policy_rate_lag1, usd_ghs_lag1, and inflation_lag1; usd_ghs_lag3 "
                "is taken from recent_fx.json at index -3 (T-2)."
            ),
        }
    )

    write_json(metadata_path, metadata)
    write_json(MODELS_DIR / "recent_fx.json", recent_fx)
    write_json(
        FRONTEND_PUBLIC / "historical_inflation.json",
        [
            {
                "date": row["date"].strftime("%Y-%m-%d"),
                "value": float(row["inflation_yoy"]),
            }
            for _, row in cleaned.sort_values("date").iterrows()
        ],
    )

    print(f"Enriched metadata: {metadata_path}")
    print(f"Recent FX (last four months): {recent_fx}")
    print(f"Historical inflation: {FRONTEND_PUBLIC / 'historical_inflation.json'}")
    print(f"Feature order: {features}")


if __name__ == "__main__":
    main()
