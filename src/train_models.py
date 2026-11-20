import json
import sys
from datetime import datetime, timezone

import joblib
import numpy as np
import pandas as pd
import sklearn
import statsmodels
import statsmodels.api as sm
from sklearn.ensemble import RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit
from statsmodels.stats.outliers_influence import variance_inflation_factor

import config as cfg
from clean_features import validate_cleaned


def load_dataset() -> pd.DataFrame:
    path = cfg.DATA_PROCESSED / "cleaned_data.csv"
    if not path.exists():
        raise FileNotFoundError(f"Cleaned dataset not found: {path}")

    frame = pd.read_csv(path, parse_dates=["date"])
    required = ["date", cfg.TARGET, "policy_rate", "usd_ghs"] + cfg.FEATURES
    missing = [column for column in required if column not in frame.columns]
    if missing:
        raise ValueError(f"Cleaned dataset is missing columns: {missing}")

    frame = frame.sort_values("date").reset_index(drop=True)
    validate_cleaned(frame)
    return frame


def split_dataset(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    test_start = pd.Timestamp(cfg.TEST_START)
    train = frame[frame["date"] < test_start].copy().reset_index(drop=True)
    test = frame[frame["date"] >= test_start].copy().reset_index(drop=True)

    if train.empty or test.empty:
        raise ValueError("Chronological split produced an empty train or test set")
    if train["date"].max() > pd.Timestamp(cfg.TRAIN_END):
        raise ValueError("Training data extends beyond TRAIN_END")
    if train["date"].max() >= test["date"].min():
        raise ValueError("Training and test periods overlap")
    if len(train) + len(test) != len(frame):
        raise ValueError("Split does not preserve all rows")
    if not train["date"].is_monotonic_increasing or not test["date"].is_monotonic_increasing:
        raise ValueError("Split data is not sorted chronologically")

    return train, test


def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    if y_true.shape != y_pred.shape:
        raise ValueError("y_true and y_pred must have the same shape")
    if np.isnan(y_true).any() or np.isnan(y_pred).any():
        raise ValueError("Metrics cannot be computed with missing values")

    errors = y_true - y_pred
    return {
        "n": int(y_true.size),
        "r2": float(r2_score(y_true, y_pred)),
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
        "mape_pct": float(np.mean(np.abs(errors / y_true)) * 100.0),
        "mean_error": float(np.mean(errors)),
        "max_abs_error": float(np.max(np.abs(errors))),
    }


def build_linear_regression() -> LinearRegression:
    return LinearRegression()


def build_random_forest() -> RandomForestRegressor:
    return RandomForestRegressor(
        n_estimators=cfg.RF_N_ESTIMATORS,
        random_state=cfg.SEED,
        n_jobs=cfg.RF_N_JOBS,
    )


def build_shallow_random_forest() -> RandomForestRegressor:
    return RandomForestRegressor(
        n_estimators=cfg.RF_N_ESTIMATORS,
        max_depth=cfg.RF_SHALLOW_MAX_DEPTH,
        min_samples_leaf=cfg.RF_SHALLOW_MIN_SAMPLES_LEAF,
        random_state=cfg.SEED,
        n_jobs=cfg.RF_N_JOBS,
    )


def time_series_cv() -> TimeSeriesSplit:
    return TimeSeriesSplit(n_splits=cfg.CV_SPLITS, test_size=cfg.CV_TEST_SIZE)


def fit_and_evaluate(
    name: str,
    model,
    train: pd.DataFrame,
    test: pd.DataFrame,
) -> dict:
    model.fit(train[cfg.FEATURES], train[cfg.TARGET])
    train_pred = model.predict(train[cfg.FEATURES])
    test_pred = model.predict(test[cfg.FEATURES])
    return {
        "model": name,
        "estimator": model,
        "train_pred": train_pred,
        "test_pred": test_pred,
        "train_metrics": compute_metrics(train[cfg.TARGET].to_numpy(), train_pred),
        "test_metrics": compute_metrics(test[cfg.TARGET].to_numpy(), test_pred),
    }


def fit_and_evaluate_anchored(
    name: str,
    model,
    train: pd.DataFrame,
    test: pd.DataFrame,
) -> dict:
    train_baseline = train["inflation_lag1"].to_numpy()
    test_baseline = test["inflation_lag1"].to_numpy()
    train_residual = train[cfg.TARGET].to_numpy() - train_baseline

    model.fit(train[cfg.FEATURES], train_residual)
    train_pred = train_baseline + model.predict(train[cfg.FEATURES])
    test_pred = test_baseline + model.predict(test[cfg.FEATURES])
    return {
        "model": name,
        "estimator": model,
        "train_pred": train_pred,
        "test_pred": test_pred,
        "train_metrics": compute_metrics(train[cfg.TARGET].to_numpy(), train_pred),
        "test_metrics": compute_metrics(test[cfg.TARGET].to_numpy(), test_pred),
    }


def cross_validate_level_model(
    name: str,
    model_factory,
    train: pd.DataFrame,
) -> pd.DataFrame:
    features = train[cfg.FEATURES].to_numpy()
    target = train[cfg.TARGET].to_numpy()
    rows = []
    for fold, (train_idx, val_idx) in enumerate(time_series_cv().split(features), start=1):
        model = model_factory()
        model.fit(features[train_idx], target[train_idx])
        train_metrics = compute_metrics(target[train_idx], model.predict(features[train_idx]))
        val_metrics = compute_metrics(target[val_idx], model.predict(features[val_idx]))
        rows.append(
            {
                "model": name,
                "target_representation": "level",
                "fold": fold,
                "train_start": train["date"].iloc[train_idx].min(),
                "train_end": train["date"].iloc[train_idx].max(),
                "val_start": train["date"].iloc[val_idx].min(),
                "val_end": train["date"].iloc[val_idx].max(),
                "train_n": int(len(train_idx)),
                "val_n": int(len(val_idx)),
                "train_r2": train_metrics["r2"],
                "train_mae": train_metrics["mae"],
                "train_rmse": train_metrics["rmse"],
                "val_r2": val_metrics["r2"],
                "val_mae": val_metrics["mae"],
                "val_rmse": val_metrics["rmse"],
            }
        )
    return pd.DataFrame(rows)


def cross_validate_anchored_model(
    name: str,
    model_factory,
    train: pd.DataFrame,
) -> pd.DataFrame:
    features = train[cfg.FEATURES].to_numpy()
    target = train[cfg.TARGET].to_numpy()
    baseline = train["inflation_lag1"].to_numpy()
    residual = target - baseline
    rows = []
    for fold, (train_idx, val_idx) in enumerate(time_series_cv().split(features), start=1):
        model = model_factory()
        model.fit(features[train_idx], residual[train_idx])
        train_pred = baseline[train_idx] + model.predict(features[train_idx])
        val_pred = baseline[val_idx] + model.predict(features[val_idx])
        train_metrics = compute_metrics(target[train_idx], train_pred)
        val_metrics = compute_metrics(target[val_idx], val_pred)
        rows.append(
            {
                "model": name,
                "target_representation": "residual",
                "fold": fold,
                "train_start": train["date"].iloc[train_idx].min(),
                "train_end": train["date"].iloc[train_idx].max(),
                "val_start": train["date"].iloc[val_idx].min(),
                "val_end": train["date"].iloc[val_idx].max(),
                "train_n": int(len(train_idx)),
                "val_n": int(len(val_idx)),
                "train_r2": train_metrics["r2"],
                "train_mae": train_metrics["mae"],
                "train_rmse": train_metrics["rmse"],
                "val_r2": val_metrics["r2"],
                "val_mae": val_metrics["mae"],
                "val_rmse": val_metrics["rmse"],
            }
        )
    return pd.DataFrame(rows)


def cross_validate_persistence(train: pd.DataFrame) -> pd.DataFrame:
    target = train[cfg.TARGET].to_numpy()
    baseline = train["inflation_lag1"].to_numpy()
    rows = []
    for fold, (train_idx, val_idx) in enumerate(time_series_cv().split(target), start=1):
        train_metrics = compute_metrics(target[train_idx], baseline[train_idx])
        val_metrics = compute_metrics(target[val_idx], baseline[val_idx])
        rows.append(
            {
                "model": "persistence",
                "target_representation": "naive",
                "fold": fold,
                "train_start": train["date"].iloc[train_idx].min(),
                "train_end": train["date"].iloc[train_idx].max(),
                "val_start": train["date"].iloc[val_idx].min(),
                "val_end": train["date"].iloc[val_idx].max(),
                "train_n": int(len(train_idx)),
                "val_n": int(len(val_idx)),
                "train_r2": train_metrics["r2"],
                "train_mae": train_metrics["mae"],
                "train_rmse": train_metrics["rmse"],
                "val_r2": val_metrics["r2"],
                "val_mae": val_metrics["mae"],
                "val_rmse": val_metrics["rmse"],
            }
        )
    return pd.DataFrame(rows)


def cross_validate_train_mean(train: pd.DataFrame) -> pd.DataFrame:
    target = train[cfg.TARGET].to_numpy()
    rows = []
    for fold, (train_idx, val_idx) in enumerate(time_series_cv().split(target), start=1):
        fold_mean = float(np.mean(target[train_idx]))
        train_pred = np.full(len(train_idx), fold_mean)
        val_pred = np.full(len(val_idx), fold_mean)
        train_metrics = compute_metrics(target[train_idx], train_pred)
        val_metrics = compute_metrics(target[val_idx], val_pred)
        rows.append(
            {
                "model": "train_mean",
                "target_representation": "naive",
                "fold": fold,
                "train_start": train["date"].iloc[train_idx].min(),
                "train_end": train["date"].iloc[train_idx].max(),
                "val_start": train["date"].iloc[val_idx].min(),
                "val_end": train["date"].iloc[val_idx].max(),
                "train_n": int(len(train_idx)),
                "val_n": int(len(val_idx)),
                "train_r2": train_metrics["r2"],
                "train_mae": train_metrics["mae"],
                "train_rmse": train_metrics["rmse"],
                "val_r2": val_metrics["r2"],
                "val_mae": val_metrics["mae"],
                "val_rmse": val_metrics["rmse"],
            }
        )
    return pd.DataFrame(rows)


def tune_random_forest(
    train: pd.DataFrame,
    target_representation: str = "level",
) -> GridSearchCV:
    features = train[cfg.FEATURES]
    target = train[cfg.TARGET]
    if target_representation == "residual":
        target = target - train["inflation_lag1"]

    search = GridSearchCV(
        estimator=RandomForestRegressor(
            random_state=cfg.SEED,
            n_jobs=cfg.RF_N_JOBS,
        ),
        param_grid=cfg.RF_PARAM_GRID,
        cv=time_series_cv(),
        scoring="neg_mean_absolute_error",
        n_jobs=cfg.CV_N_JOBS,
        return_train_score=True,
        refit=True,
    )
    search.fit(features, target)
    return search


def tuning_table(search: GridSearchCV, target_representation: str) -> pd.DataFrame:
    results = pd.DataFrame(search.cv_results_).copy()
    results["target_representation"] = target_representation
    results["cv_mae_mean"] = -results["mean_test_score"]
    results["cv_mae_std"] = results["std_test_score"]
    results["train_mae_mean"] = -results["mean_train_score"]
    results["params"] = results["params"].astype(str)
    columns = [
        "target_representation",
        "rank_test_score",
        "cv_mae_mean",
        "cv_mae_std",
        "train_mae_mean",
        "params",
    ]
    return results[columns].sort_values(
        ["target_representation", "rank_test_score"]
    ).reset_index(drop=True)


def linear_regression_diagnostics(train: pd.DataFrame) -> tuple[pd.DataFrame, str, dict]:
    features = train[cfg.FEATURES]
    target = train[cfg.TARGET]
    design = sm.add_constant(features, has_constant="add")
    ols = sm.OLS(target, design).fit()

    confidence = ols.conf_int()
    vif_values = {}
    for position, feature in enumerate(design.columns):
        if feature == "const":
            continue
        vif_values[feature] = float(variance_inflation_factor(design.to_numpy(), position))

    records = []
    for feature in design.columns:
        records.append(
            {
                "feature": feature,
                "coefficient": float(ols.params[feature]),
                "std_error": float(ols.bse[feature]),
                "t_value": float(ols.tvalues[feature]),
                "p_value": float(ols.pvalues[feature]),
                "ci_lower": float(confidence.loc[feature, 0]),
                "ci_upper": float(confidence.loc[feature, 1]),
                "vif": None if feature == "const" else vif_values[feature],
            }
        )

    diagnostics = {
        "r_squared": float(ols.rsquared),
        "adjusted_r_squared": float(ols.rsquared_adj),
        "f_statistic": float(ols.fvalue),
        "f_p_value": float(ols.f_pvalue),
        "durbin_watson": float(sm.stats.durbin_watson(ols.resid)),
        "condition_number": float(np.linalg.cond(design.to_numpy())),
        "max_vif": float(max(vif_values.values())),
        "n_observations": int(ols.nobs),
    }
    return pd.DataFrame(records), ols.summary().as_text(), diagnostics


def random_forest_importances(
    model: RandomForestRegressor,
    train: pd.DataFrame,
    test: pd.DataFrame,
) -> pd.DataFrame:
    train_permutation = permutation_importance(
        model,
        train[cfg.FEATURES],
        train[cfg.TARGET],
        n_repeats=cfg.PERMUTATION_REPEATS,
        random_state=cfg.SEED,
        scoring="neg_mean_absolute_error",
        n_jobs=cfg.CV_N_JOBS,
    )
    test_permutation = permutation_importance(
        model,
        test[cfg.FEATURES],
        test[cfg.TARGET],
        n_repeats=cfg.PERMUTATION_REPEATS,
        random_state=cfg.SEED,
        scoring="neg_mean_absolute_error",
        n_jobs=cfg.CV_N_JOBS,
    )

    return pd.DataFrame(
        {
            "feature": cfg.FEATURES,
            "importance_impurity": model.feature_importances_,
            "permutation_mae_train_mean": train_permutation.importances_mean,
            "permutation_mae_train_std": train_permutation.importances_std,
            "permutation_mae_test_mean": test_permutation.importances_mean,
            "permutation_mae_test_std": test_permutation.importances_std,
        }
    ).sort_values("importance_impurity", ascending=False).reset_index(drop=True)


def summarise_folds(fold_frame: pd.DataFrame) -> dict[str, float]:
    return {
        "cv_mae_mean": float(fold_frame["val_mae"].mean()),
        "cv_mae_std": float(fold_frame["val_mae"].std(ddof=0)),
        "cv_rmse_mean": float(fold_frame["val_rmse"].mean()),
        "cv_r2_mean": float(fold_frame["val_r2"].mean()),
    }


def run_training() -> dict:
    frame = load_dataset()
    train, test = split_dataset(frame)

    linear = fit_and_evaluate("linear_regression", build_linear_regression(), train, test)
    forest = fit_and_evaluate("random_forest_default", build_random_forest(), train, test)
    shallow = fit_and_evaluate(
        "random_forest_shallow", build_shallow_random_forest(), train, test
    )

    forest_search = tune_random_forest(train, target_representation="level")
    tuned = fit_and_evaluate(
        "random_forest_cv_tuned",
        forest_search.best_estimator_,
        train,
        test,
    )

    anchored = fit_and_evaluate_anchored(
        "random_forest_anchored_default",
        build_random_forest(),
        train,
        test,
    )
    anchored_search = tune_random_forest(train, target_representation="residual")
    anchored_tuned = fit_and_evaluate_anchored(
        "random_forest_anchored_cv_tuned",
        anchored_search.best_estimator_,
        train,
        test,
    )

    persistence_predictions = test["inflation_lag1"].to_numpy()
    persistence_train_predictions = train["inflation_lag1"].to_numpy()
    persistence = {
        "model": "persistence",
        "train_pred": persistence_train_predictions,
        "test_pred": persistence_predictions,
        "train_metrics": compute_metrics(train[cfg.TARGET].to_numpy(), persistence_train_predictions),
        "test_metrics": compute_metrics(test[cfg.TARGET].to_numpy(), persistence_predictions),
    }

    train_mean_value = float(train[cfg.TARGET].mean())
    train_mean_predictions = np.full(len(test), train_mean_value)
    train_mean_train_predictions = np.full(len(train), train_mean_value)
    train_mean = {
        "model": "train_mean",
        "train_pred": train_mean_train_predictions,
        "test_pred": train_mean_predictions,
        "train_metrics": compute_metrics(train[cfg.TARGET].to_numpy(), train_mean_train_predictions),
        "test_metrics": compute_metrics(test[cfg.TARGET].to_numpy(), train_mean_predictions),
    }

    fold_frames = [
        cross_validate_level_model("linear_regression", build_linear_regression, train),
        cross_validate_level_model("random_forest_default", build_random_forest, train),
        cross_validate_level_model("random_forest_shallow", build_shallow_random_forest, train),
        cross_validate_anchored_model("random_forest_anchored_default", build_random_forest, train),
        cross_validate_persistence(train),
        cross_validate_train_mean(train),
    ]
    cv_results = pd.concat(fold_frames, ignore_index=True)
    cv_summary = {
        name: summarise_folds(group)
        for name, group in cv_results.groupby("model", sort=False)
    }

    tuned_best_index = int(forest_search.best_index_)
    tuned_cv = {
        "cv_mae_mean": float(-forest_search.cv_results_["mean_test_score"][tuned_best_index]),
        "cv_mae_std": float(forest_search.cv_results_["std_test_score"][tuned_best_index]),
    }
    anchored_tuned_best_index = int(anchored_search.best_index_)
    anchored_tuned_cv = {
        "cv_mae_mean": float(-anchored_search.cv_results_["mean_test_score"][anchored_tuned_best_index]),
        "cv_mae_std": float(anchored_search.cv_results_["std_test_score"][anchored_tuned_best_index]),
    }

    tuning = pd.concat(
        [
            tuning_table(forest_search, "level"),
            tuning_table(anchored_search, "residual"),
        ],
        ignore_index=True,
    )

    coefficients, ols_summary, ols_diagnostics = linear_regression_diagnostics(train)
    sklearn_intercept = float(linear["estimator"].intercept_)
    sklearn_coefficients = linear["estimator"].coef_
    ols_coefficients = coefficients.set_index("feature").loc[cfg.FEATURES, "coefficient"].to_numpy()
    if not np.allclose(sklearn_coefficients, ols_coefficients, atol=1e-10):
        raise AssertionError("sklearn and statsmodels linear coefficients do not match")
    ols_intercept = float(coefficients.set_index("feature").loc["const", "coefficient"])
    if not np.isclose(sklearn_intercept, ols_intercept, atol=1e-10):
        raise AssertionError("sklearn and statsmodels intercepts do not match")

    importances = random_forest_importances(forest["estimator"], train, test)

    predictions = pd.DataFrame(
        {
            "date": test["date"],
            "actual": test[cfg.TARGET],
            "persistence_pred": persistence["test_pred"],
            "linear_regression_pred": linear["test_pred"],
            "random_forest_pred": forest["test_pred"],
        }
    )

    predictions_sensitivity = pd.DataFrame(
        {
            "date": test["date"],
            "actual": test[cfg.TARGET],
            "inflation_lag1": test["inflation_lag1"],
            "persistence_pred": persistence["test_pred"],
            "train_mean_pred": train_mean["test_pred"],
            "linear_regression_pred": linear["test_pred"],
            "random_forest_default_pred": forest["test_pred"],
            "random_forest_shallow_pred": shallow["test_pred"],
            "random_forest_cv_tuned_pred": tuned["test_pred"],
            "random_forest_anchored_default_pred": anchored["test_pred"],
            "random_forest_anchored_cv_tuned_pred": anchored_tuned["test_pred"],
        }
    )

    model_results = {
        "linear_regression": linear,
        "random_forest_default": forest,
        "random_forest_shallow": shallow,
        "random_forest_cv_tuned": tuned,
        "random_forest_anchored_default": anchored,
        "random_forest_anchored_cv_tuned": anchored_tuned,
        "persistence": persistence,
        "train_mean": train_mean,
    }

    sensitive_models = {
        "linear_regression": "Primary linear model; level target",
        "random_forest_default": "Primary non-linear benchmark; level target, default settings",
        "random_forest_shallow": "Shallow-depth sensitivity variant; level target",
        "random_forest_cv_tuned": "CV-tuned sensitivity variant; level target",
        "random_forest_anchored_default": "Persistence-anchored RF; residual target, default settings",
        "random_forest_anchored_cv_tuned": "Persistence-anchored RF; residual target, CV-tuned",
        "persistence": "Naive benchmark: predict last month's inflation",
        "train_mean": "Naive benchmark: predict training-set mean",
    }

    sensitivity_rows = []
    for name, result in model_results.items():
        if name in cv_summary:
            cv_metrics = cv_summary[name]
        elif name == "random_forest_cv_tuned":
            cv_metrics = tuned_cv
        elif name == "random_forest_anchored_cv_tuned":
            cv_metrics = anchored_tuned_cv
        else:
            cv_metrics = {"cv_mae_mean": np.nan, "cv_mae_std": np.nan}

        sensitivity_rows.append(
            {
                "model": name,
                "notes": sensitive_models[name],
                "r2_train": result["train_metrics"]["r2"],
                "mae_train": result["train_metrics"]["mae"],
                "rmse_train": result["train_metrics"]["rmse"],
                "r2_test": result["test_metrics"]["r2"],
                "mae_test": result["test_metrics"]["mae"],
                "rmse_test": result["test_metrics"]["rmse"],
                "mape_test_pct": result["test_metrics"]["mape_pct"],
                "max_abs_error_test": result["test_metrics"]["max_abs_error"],
                "cv_mae_mean": cv_metrics["cv_mae_mean"],
                "cv_mae_std": cv_metrics["cv_mae_std"],
            }
        )
    sensitivity = pd.DataFrame(sensitivity_rows)

    primary_names = ["linear_regression", "random_forest_default", "persistence"]
    comparison = sensitivity[sensitivity["model"].isin(primary_names)].copy()
    comparison["mae_gap_train_minus_test"] = comparison["mae_train"] - comparison["mae_test"]
    comparison = comparison[
        [
            "model",
            "notes",
            "r2_train",
            "mae_train",
            "rmse_train",
            "r2_test",
            "mae_test",
            "rmse_test",
            "mae_gap_train_minus_test",
            "cv_mae_mean",
            "cv_mae_std",
        ]
    ]

    metadata = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "python": sys.version,
        "sklearn": sklearn.__version__,
        "statsmodels": statsmodels.__version__,
        "pandas": pd.__version__,
        "numpy": np.__version__,
        "seed": cfg.SEED,
        "features": cfg.FEATURES,
        "target": cfg.TARGET,
        "train_start": train["date"].min().strftime("%Y-%m-%d"),
        "train_end": train["date"].max().strftime("%Y-%m-%d"),
        "test_start": test["date"].min().strftime("%Y-%m-%d"),
        "test_end": test["date"].max().strftime("%Y-%m-%d"),
        "train_rows": int(len(train)),
        "test_rows": int(len(test)),
        "primary_models": ["linear_regression", "random_forest_default"],
        "random_forest_params": {
            "n_estimators": cfg.RF_N_ESTIMATORS,
            "random_state": cfg.SEED,
            "n_jobs": cfg.RF_N_JOBS,
        },
        "random_forest_cv_tuned_params": forest_search.best_params_,
        "random_forest_anchored_cv_tuned_params": anchored_search.best_params_,
        "cv": {
            "n_splits": cfg.CV_SPLITS,
            "test_size": cfg.CV_TEST_SIZE,
            "scoring": "neg_mean_absolute_error",
        },
        "linear_regression_ols": ols_diagnostics,
        "notes": "Primary comparison uses level-target LinearRegression and the default RandomForestRegressor. Anchored RF variants are diagnostics for tree extrapolation and are not primary models.",
    }

    return {
        "frame": frame,
        "train": train,
        "test": test,
        "results": model_results,
        "comparison": comparison,
        "sensitivity": sensitivity,
        "cv_results": cv_results,
        "tuning": tuning,
        "coefficients": coefficients,
        "ols_summary": ols_summary,
        "ols_diagnostics": ols_diagnostics,
        "importances": importances,
        "predictions": predictions,
        "predictions_sensitivity": predictions_sensitivity,
        "best_rf_params": forest_search.best_params_,
        "best_anchored_rf_params": anchored_search.best_params_,
        "metadata": metadata,
        "fold_frames": fold_frames,
    }


def write_outputs(state: dict) -> None:
    cfg.REPORTS.mkdir(parents=True, exist_ok=True)
    cfg.DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    cfg.MODELS.mkdir(parents=True, exist_ok=True)

    state["comparison"].to_csv(cfg.REPORTS / "model_comparison.csv", index=False, float_format="%.6f")
    state["sensitivity"].to_csv(cfg.REPORTS / "model_sensitivity.csv", index=False, float_format="%.6f")
    state["cv_results"].to_csv(cfg.REPORTS / "cv_results.csv", index=False, float_format="%.6f")
    state["tuning"].to_csv(cfg.REPORTS / "model_tuning.csv", index=False, float_format="%.6f")
    state["coefficients"].to_csv(cfg.REPORTS / "coefficients.csv", index=False, float_format="%.6f")
    state["importances"].to_csv(cfg.REPORTS / "importances.csv", index=False, float_format="%.6f")
    state["predictions"].to_csv(cfg.DATA_PROCESSED / "predictions.csv", index=False)
    state["predictions_sensitivity"].to_csv(
        cfg.DATA_PROCESSED / "predictions_sensitivity.csv", index=False
    )
    (cfg.REPORTS / "linear_regression_summary.txt").write_text(
        state["ols_summary"], encoding="utf-8"
    )

    joblib.dump(
        state["results"]["linear_regression"]["estimator"],
        cfg.MODELS / "linear_regression.joblib",
    )
    joblib.dump(
        state["results"]["random_forest_default"]["estimator"],
        cfg.MODELS / "random_forest.joblib",
    )
    joblib.dump(
        state["results"]["random_forest_cv_tuned"]["estimator"],
        cfg.MODELS / "random_forest_cv_tuned.joblib",
    )
    joblib.dump(
        state["results"]["random_forest_anchored_cv_tuned"]["estimator"],
        cfg.MODELS / "random_forest_anchored_cv_tuned.joblib",
    )
    (cfg.MODELS / "model_metadata.json").write_text(
        json.dumps(state["metadata"], indent=2), encoding="utf-8"
    )


def print_summary(state: dict) -> None:
    train = state["train"]
    test = state["test"]
    comparison = state["comparison"]
    sensitivity = state["sensitivity"]
    importances = state["importances"]

    print(f"Train rows: {len(train)} ({train['date'].min().date()} to {train['date'].max().date()})")
    print(f"Test rows: {len(test)} ({test['date'].min().date()} to {test['date'].max().date()})")
    print(f"Features: {cfg.FEATURES}")
    print("\nPrimary comparison:")
    print(
        comparison[
            ["model", "r2_test", "mae_test", "rmse_test", "mae_train", "cv_mae_mean"]
        ].to_string(index=False)
    )
    print("\nSensitivity variants:")
    print(
        sensitivity[
            ["model", "r2_test", "mae_test", "rmse_test", "cv_mae_mean"]
        ].to_string(index=False)
    )
    print("\nRandom Forest feature importances:")
    print(
        importances[
            ["feature", "importance_impurity", "permutation_mae_test_mean"]
        ].to_string(index=False)
    )
    print(f"\nBest level-target RF params: {state['best_rf_params']}")
    print(f"Best anchored RF params: {state['best_anchored_rf_params']}")
    print(f"OLS condition number: {state['ols_diagnostics']['condition_number']:.2f}")
    print(f"OLS max VIF: {state['ols_diagnostics']['max_vif']:.2f}")
    print("\nWritten artefacts:")
    print(f"- {cfg.REPORTS / 'model_comparison.csv'}")
    print(f"- {cfg.REPORTS / 'model_sensitivity.csv'}")
    print(f"- {cfg.REPORTS / 'cv_results.csv'}")
    print(f"- {cfg.REPORTS / 'model_tuning.csv'}")
    print(f"- {cfg.REPORTS / 'coefficients.csv'}")
    print(f"- {cfg.REPORTS / 'importances.csv'}")
    print(f"- {cfg.REPORTS / 'linear_regression_summary.txt'}")
    print(f"- {cfg.DATA_PROCESSED / 'predictions.csv'}")
    print(f"- {cfg.DATA_PROCESSED / 'predictions_sensitivity.csv'}")
    print(f"- {cfg.MODELS}")


def main() -> None:
    state = run_training()
    write_outputs(state)
    print_summary(state)


if __name__ == "__main__":
    main()
