import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import config as cfg
import train_models


@pytest.fixture(scope="module")
def state() -> dict:
    return train_models.run_training()


def test_chronological_split() -> None:
    frame = train_models.load_dataset()
    train, test = train_models.split_dataset(frame)

    assert len(train) == 33
    assert len(test) == 24
    assert train["date"].max() == pd.Timestamp("2023-12-01")
    assert test["date"].min() == pd.Timestamp("2024-01-01")
    assert train["date"].max() < test["date"].min()
    assert set(train["date"]).isdisjoint(set(test["date"]))
    assert len(train) + len(test) == len(frame)


def test_features_are_lagged_and_target_excluded() -> None:
    assert cfg.TARGET not in cfg.FEATURES
    assert set(cfg.FEATURES) == {
        "policy_rate_lag1",
        "usd_ghs_lag1",
        "usd_ghs_lag3",
        "inflation_lag1",
    }
    for feature in cfg.FEATURES:
        assert feature.endswith("lag1") or feature.endswith("lag3")


def test_metrics_perfect_prediction() -> None:
    target = np.array([1.0, 2.0, 3.0])
    metrics = train_models.compute_metrics(target, target)

    assert metrics["r2"] == pytest.approx(1.0)
    assert metrics["mae"] == pytest.approx(0.0)
    assert metrics["rmse"] == pytest.approx(0.0)
    assert metrics["mape_pct"] == pytest.approx(0.0)


def test_metrics_reject_missing_values() -> None:
    with pytest.raises(ValueError):
        train_models.compute_metrics(
            np.array([1.0, np.nan]),
            np.array([1.0, 2.0]),
        )


def test_predictions_match_test_period(state: dict) -> None:
    predictions = state["predictions"]
    test = state["test"]

    assert len(predictions) == len(test) == 24
    assert predictions["date"].tolist() == test["date"].tolist()
    assert predictions["actual"].tolist() == test[cfg.TARGET].tolist()
    prediction_columns = [
        "persistence_pred",
        "linear_regression_pred",
        "random_forest_pred",
    ]
    assert not predictions[prediction_columns].isna().any().any()


def test_primary_models_use_identical_features(state: dict) -> None:
    assert len(state["results"]["linear_regression"]["test_pred"]) == len(state["test"])
    assert len(state["results"]["random_forest_default"]["test_pred"]) == len(state["test"])
    assert state["metadata"]["features"] == cfg.FEATURES


def test_linear_coefficients_match_statsmodels(state: dict) -> None:
    coefficients = state["coefficients"].set_index("feature")
    estimator = state["results"]["linear_regression"]["estimator"]

    assert math.isclose(
        estimator.intercept_,
        coefficients.loc["const", "coefficient"],
        rel_tol=0,
        abs_tol=1e-10,
    )
    for feature, coefficient in zip(cfg.FEATURES, estimator.coef_):
        assert math.isclose(
            coefficient,
            coefficients.loc[feature, "coefficient"],
            rel_tol=0,
            abs_tol=1e-10,
        )


def test_importances_complete(state: dict) -> None:
    importances = state["importances"]

    assert set(importances["feature"]) == set(cfg.FEATURES)
    assert len(importances) == len(cfg.FEATURES)
    assert np.isclose(importances["importance_impurity"].sum(), 1.0)
