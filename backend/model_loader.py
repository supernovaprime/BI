from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

try:
    from .schemas import PredictionRequest, PredictionResponse
except ImportError:
    from schemas import PredictionRequest, PredictionResponse

BACKEND_DIR = Path(__file__).resolve().parent
ROOT = BACKEND_DIR.parent
MODELS_DIR = ROOT / "models"

MODEL_CANDIDATES = {
    "linear_regression": ("lr_model.joblib", "linear_regression.joblib"),
    "random_forest": ("rf_model.joblib", "random_forest.joblib"),
}


class ArtefactError(RuntimeError):
    """Raised when a required artefact is missing, malformed, or inconsistent."""


class FeatureConstructionError(ValueError):
    """Raised when the feature vector cannot be built exactly."""


def _read_json(path: Path) -> Any:
    if not path.exists():
        raise ArtefactError(f"Missing required artefact: {path}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ArtefactError(f"Cannot read valid JSON from {path}: {exc}") from exc


def _resolve_model(name: str) -> Path:
    for filename in MODEL_CANDIDATES[name]:
        candidate = MODELS_DIR / filename
        if candidate.exists():
            return candidate
    expected = " or ".join(str(MODELS_DIR / item) for item in MODEL_CANDIDATES[name])
    raise ArtefactError(f"Missing model artefact for {name}: expected {expected}")


def _validate_metadata(metadata: Any) -> None:
    if not isinstance(metadata, dict):
        raise ArtefactError("model_metadata.json must contain a JSON object")
    required = [
        "features",
        "feature_mapping",
        "feature_ranges",
        "ui_inputs",
        "test_metrics",
        "latest_observation",
    ]
    missing = [key for key in required if key not in metadata]
    if missing:
        raise ArtefactError(
            f"model_metadata.json is malformed; missing keys: {missing}"
        )
    features = metadata["features"]
    if not isinstance(features, list) or not features:
        raise ArtefactError("model_metadata.json features must be a non-empty list")
    if not all(isinstance(feature, str) for feature in features):
        raise ArtefactError("Every feature name must be a string")
    if not isinstance(metadata["feature_mapping"], dict):
        raise ArtefactError("feature_mapping must be an object")
    if set(metadata["feature_mapping"]) != set(features):
        raise ArtefactError(
            "feature_mapping keys must match the metadata feature order exactly"
        )
    for feature in features:
        if feature not in metadata["feature_ranges"]:
            raise ArtefactError(f"feature_ranges is missing {feature}")


class ModelService:
    def __init__(self) -> None:
        self.metadata = _read_json(MODELS_DIR / "model_metadata.json")
        _validate_metadata(self.metadata)

        self.features: list[str] = list(self.metadata["features"])
        self.feature_ranges: dict[str, dict[str, float]] = self.metadata[
            "feature_ranges"
        ]
        self.feature_mapping: dict[str, dict[str, Any]] = self.metadata[
            "feature_mapping"
        ]
        self.recent_fx = _read_json(MODELS_DIR / "recent_fx.json")
        if (
            not isinstance(self.recent_fx, list)
            or len(self.recent_fx) < 4
            or not all(isinstance(value, (int, float)) for value in self.recent_fx)
        ):
            raise ArtefactError(
                "recent_fx.json must be a list of at least four numeric monthly values"
            )

        self.linear_regression = joblib.load(_resolve_model("linear_regression"))
        self.random_forest = joblib.load(_resolve_model("random_forest"))
        self._validate_model_features()

    def _validate_model_features(self) -> None:
        for label, model in [
            ("linear_regression", self.linear_regression),
            ("random_forest", self.random_forest),
        ]:
            model_features = getattr(model, "feature_names_in_", None)
            if model_features is None:
                raise ArtefactError(
                    f"{label} does not expose feature_names_in_; cannot verify feature order"
                )
            if list(model_features) != self.features:
                raise ArtefactError(
                    f"{label} feature order {list(model_features)} does not match "
                    f"metadata order {self.features}"
                )

    def _feature_value(self, feature: str, request: PredictionRequest) -> float:
        mapping = self.feature_mapping[feature]
        source = mapping.get("source")
        if source == "request":
            input_name = mapping.get("input")
            if not isinstance(input_name, str) or not hasattr(request, input_name):
                raise FeatureConstructionError(
                    f"Cannot build {feature}: unknown request input {input_name!r}"
                )
            return float(getattr(request, input_name))
        if source == "recent_fx":
            index = mapping.get("index")
            if not isinstance(index, int):
                raise FeatureConstructionError(
                    f"Cannot build {feature}: recent_fx index is invalid"
                )
            try:
                return float(self.recent_fx[index])
            except IndexError as exc:
                raise FeatureConstructionError(
                    f"Cannot build {feature}: recent_fx has no value at index {index}"
                ) from exc
        raise FeatureConstructionError(
            f"Cannot build {feature}: unsupported source {source!r}"
        )

    def build_features(self, request: PredictionRequest) -> pd.DataFrame:
        values: dict[str, float] = {}
        for feature in self.features:
            value = self._feature_value(feature, request)
            if not isinstance(value, (int, float)) or pd.isna(value):
                raise FeatureConstructionError(
                    f"Cannot build {feature}: value is missing or non-numeric"
                )
            values[feature] = float(value)
        return pd.DataFrame([values], columns=self.features)

    def _build_warnings(self, frame: pd.DataFrame) -> list[str]:
        warnings: list[str] = []
        for feature in self.features:
            bounds = self.feature_ranges[feature]
            value = float(frame.iloc[0][feature])
            minimum = float(bounds["min"])
            maximum = float(bounds["max"])
            if value < minimum or value > maximum:
                warnings.append(
                    f"{feature} = {value:.2f} is outside the training range "
                    f"[{minimum:.2f}, {maximum:.2f}]."
                )
        return warnings

    def predict(self, request: PredictionRequest) -> PredictionResponse:
        frame = self.build_features(request)
        warnings = self._build_warnings(frame)

        linear_prediction = float(self.linear_regression.predict(frame)[0])
        forest_prediction = float(self.random_forest.predict(frame)[0])
        persistence_prediction = float(request.inflation_lag1)

        return PredictionResponse(
            persistence=persistence_prediction,
            linear_regression=linear_prediction,
            random_forest=forest_prediction,
            input_warnings=warnings,
        )
