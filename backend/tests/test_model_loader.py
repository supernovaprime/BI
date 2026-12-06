from __future__ import annotations

import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import model_loader  # noqa: E402
from model_loader import ArtefactError, FeatureConstructionError, ModelService  # noqa: E402
from schemas import PredictionRequest  # noqa: E402


def test_missing_metadata_fails_at_startup(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(model_loader, "MODELS_DIR", tmp_path)
    with pytest.raises(ArtefactError, match="Missing required artefact"):
        ModelService()


def test_malformed_metadata_fails_at_startup(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    (tmp_path / "model_metadata.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(model_loader, "MODELS_DIR", tmp_path)
    with pytest.raises(ArtefactError, match="missing keys"):
        ModelService()


def test_unknown_feature_source_is_not_silently_filled() -> None:
    service = ModelService()
    service.feature_mapping["policy_rate_lag1"] = {"source": "unsupported"}
    request = PredictionRequest(
        policy_rate=18.0,
        usd_ghs=11.27835,
        inflation_lag1=5.4,
    )
    with pytest.raises(FeatureConstructionError, match="unsupported source"):
        service.build_features(request)
