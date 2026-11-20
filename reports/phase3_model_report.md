# Phase 3 — Model Training Report

**Date:** 2026-11-20  
**Input:** `data/processed/cleaned_data.csv` (57 monthly rows, 2021-04 to 2025-12)  
**Script:** `src/train_models.py`  
**Outputs:** `reports/model_comparison.csv`, `reports/model_sensitivity.csv`, `reports/cv_results.csv`, `reports/model_tuning.csv`, `reports/coefficients.csv`, `reports/importances.csv`, `reports/linear_regression_summary.txt`, `data/processed/predictions.csv`, `data/processed/predictions_sensitivity.csv`, `models/`  
**Status:** Phase 3 gate — passed; all artefacts generated, tests pass, outputs reproducible.

---

## 1. Chronological split

| Split | Rows | Period |
|---|---:|---|
| Train | 33 | 2021-04-01 to 2023-12-01 |
| Test | 24 | 2024-01-01 to 2025-12-01 |

- Split is strictly chronological: `date < 2024-01-01` for train and `date >= 2024-01-01` for test.
- No shuffle, no random split, and no overlap; `train.max(date) < test.min(date)` is enforced in code.
- Both primary models use the same feature list and the same split:

`policy_rate_lag1`, `usd_ghs_lag1`, `usd_ghs_lag3`, `inflation_lag1`

- Target: `inflation_yoy` (percentage points).
- All features are lagged; no current-month policy rate or exchange rate is used.

---

## 2. Models and validation protocol

### Primary models

| Model | Specification | Target representation |
|---|---|---|
| Linear Regression | `sklearn.linear_model.LinearRegression()` | Level (`inflation_yoy`) |
| Random Forest | `RandomForestRegressor(n_estimators=100, random_state=42)` | Level (`inflation_yoy`) |

### Baselines

| Baseline | Definition |
|---|---|
| Persistence | Predict this month's inflation as last month's inflation (`inflation_lag1`) |
| Train mean | Predict the training-set mean for every test month |

### Intensive testing

- **Expanding-window time-series CV** on the training set only: 3 folds, `test_size=6`, giving training windows of 15, 21, and 27 months. The test set is never used for tuning or model selection.
- **Random Forest tuning:** `GridSearchCV` over 48 combinations of `n_estimators`, `max_depth`, `min_samples_leaf`, and `max_features`, scored by CV MAE.
- **Sensitivity variants:** shallow RF, CV-tuned RF, and persistence-anchored RF (residual target) in both default and CV-tuned forms.
- **Linear Regression diagnostics:** statsmodels OLS, coefficient standard errors, p-values, confidence intervals, VIF, condition number, Durbin-Watson, and residual normality tests.
- **Random Forest diagnostics:** impurity importance plus train/test permutation importance (30 repeats, MAE scoring).
- **Overfitting checks:** train vs test metrics, CV vs holdout metrics, and train-test MAE gaps.
- **Reproducibility:** fixed seed 42; two consecutive runs produced byte-identical CSV artefacts.
- **Automated tests:** `tests/test_train_models.py` verifies split boundaries, lagged features, metrics, prediction shape, coefficient agreement, and importance completeness. `pytest -q` → **12 passed**.

---

## 3. Primary comparison

| Model | Train R² | Train MAE | Test R² | Test MAE | Test RMSE | Test MAPE | CV MAE (mean ± std) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Linear Regression | 0.968 | 1.775 | 0.720 | 2.684 | 3.328 | 20.49% | 5.456 ± 2.169 |
| Random Forest (default) | 0.989 | 1.040 | -0.612 | 6.079 | 7.991 | 58.45% | 8.348 ± 2.276 |
| Persistence | 0.945 | 2.427 | 0.932 | 1.267 | 1.638 | 8.97% | 3.056 ± 0.559 |
| Train mean (reference) | 0.000 | 12.785 | -2.207 | 9.351 | 11.272 | 84.08% | 18.714 ± 7.502 |

### Interpretation

- **Linear Regression is the better of the two specified models**, but it still trails the persistence benchmark on the test set.
- **The default Random Forest fails on the holdout period.** Its train R² is 0.989 but its test R² is -0.612, with a test MAE of 6.08 percentage points. It overfits the training period and then predicts roughly 22–25% inflation throughout 2024–2025 while actual inflation falls to 5.4%.
- **Persistence is the strongest benchmark:** test R² 0.932 and MAE 1.267. Inflation in this window is highly inertial, and neither specified model beats “last month’s inflation”.
- **CV tells the same ranking story:** persistence (3.056) < Linear Regression (5.456) < Random Forest (8.348). The CV folds are small and cover different regimes, so the absolute CV values are noisy, but the ordering is consistent.
- The **train mean baseline** is far worse (test MAE 9.351), confirming that the models do learn more than the unconditional mean; they simply do not beat the persistence benchmark.

---

## 4. Overfitting and extrapolation diagnostics

### Random Forest predictions

The RF predictions are almost flat around 22–25% even as actual inflation declines from 23.5% in January 2024 to 5.4% in December 2025. The test error grows through 2025:

| Period | Typical RF error |
|---|---:|
| 2024 | +2 to +5 pp |
| 2025 H1 | +4 to +11 pp |
| 2025 H2 | +11 to +17 pp |

Maximum absolute test error: **17.10 pp** (December 2025). The cause is structural: tree ensembles cannot extrapolate below the range of target values seen in training, and the training target never goes below 7.5%. The RF also overfits the training set (train MAE 1.04 vs test MAE 6.08).

### Sensitivity variants

| Variant | Target | Test R² | Test MAE | Test RMSE | CV MAE |
|---|---|---:|---:|---:|---:|
| Random Forest (default) | Level | -0.612 | 6.079 | 7.991 | 8.348 |
| Random Forest (shallow, depth 3) | Level | -0.640 | 6.287 | 8.060 | 9.164 |
| Random Forest (CV-tuned) | Level | -1.238 | 7.850 | 9.417 | 8.190 |
| Random Forest (persistence-anchored, default) | Residual | 0.863 | 1.875 | 2.327 | 4.707 |
| Random Forest (persistence-anchored, CV-tuned) | Residual | 0.909 | 1.489 | 1.896 | 3.707 |
| Persistence | Naive | 0.932 | 1.267 | 1.638 | 3.056 |

- **Depth limiting and CV tuning do not fix the level-target RF.** The best level-target configuration still has test MAE 7.85.
- **Persistence anchoring repairs most of the failure.** Training the RF on `inflation_yoy - inflation_lag1` and adding the lag back reduces test MAE from 6.08 to 1.49. This confirms that extrapolation, not the absence of non-linear signal, is the dominant problem.
- **Even the anchored RF does not beat persistence** (1.489 vs 1.267 MAE). The anchored RF is therefore retained as a diagnostic, not as a primary model.
- The anchored RF tuned parameters were `max_depth=2`, `max_features=0.75`, `min_samples_leaf=3`, `n_estimators=300`.

---

## 5. Linear Regression diagnostics

### Coefficients

| Term | Coefficient | Std. error | t | p-value | 95% CI | VIF |
|---|---:|---:|---:|---:|---|---:|
| Intercept | 5.274 | 2.575 | 2.048 | 0.050 | [-0.001, 10.548] | — |
| `policy_rate_lag1` | -0.857 | 0.498 | -1.721 | 0.096 | [-1.878, 0.163] | 47.74 |
| `usd_ghs_lag1` | 1.676 | 0.907 | 1.847 | 0.075 | [-0.182, 3.534] | 20.02 |
| `usd_ghs_lag3` | -0.573 | 0.801 | -0.715 | 0.481 | [-2.214, 1.069] | 14.97 |
| `inflation_lag1` | 1.143 | 0.076 | 15.052 | <0.001 | [0.987, 1.298] | 5.24 |

**Cautious interpretation (holding other terms constant):**

- A 1 pp higher policy rate last month is associated with **0.86 pp lower** inflation, but the p-value is 0.096 and the coefficient is unstable under multicollinearity.
- A 1 GHS/USD higher exchange rate last month is associated with **1.68 pp higher** inflation, but the p-value is 0.075 and the confidence interval crosses zero.
- The three-month-lagged exchange rate has a negative coefficient, but it is statistically indistinguishable from zero (p=0.481).
- A 1 pp higher last-month inflation is associated with **1.14 pp higher** current inflation (p<0.001), confirming strong persistence.

### Model diagnostics

- OLS R² = 0.968, adjusted R² = 0.963, F = 211.2 (p = 1.78e-20).
- Condition number = **221.22**, and VIF reaches **47.74**, indicating severe multicollinearity among the policy-rate and FX lags. Coefficient signs and magnitudes should not be treated as causal or stable.
- Durbin-Watson = 1.752 (little evidence of strong first-order autocorrelation in residuals).
- Omnibus p = 0.001 and Jarque-Bera p = 0.000275: residuals are not normal, which matters for the reported p-values; with 33 observations, inference is fragile.
- The high in-sample R² (0.968) versus test R² (0.720) is an overfitting/structural-break warning. The test period is a distinct disinflation regime.

---

## 6. Random Forest feature importance

| Feature | Impurity importance | Permutation MAE increase (train) | Permutation MAE increase (test) |
|---|---:|---:|---:|
| `inflation_lag1` | 0.684 | 9.609 | 0.267 |
| `usd_ghs_lag3` | 0.174 | 2.196 | -0.001 |
| `usd_ghs_lag1` | 0.087 | 1.830 | 0.009 |
| `policy_rate_lag1` | 0.055 | 0.878 | 0.024 |

- Both impurity and permutation importance rank **inflation persistence** first.
- The RF assigns non-trivial importance to the FX lags, unlike the weak Linear Regression FX coefficients. This is partly a consequence of multicollinearity and tree splitting behaviour, not reliable evidence of a strong FX effect.
- Test-set permutation importance is small and noisy (24 observations); the train-set values are much larger, consistent with overfitting. The negative test importance for `usd_ghs_lag3` means permuting it slightly improved test MAE, i.e. no learned test value.

---

## 7. Findings and model selection

1. **Linear Regression beats the default Random Forest** on the same test set: R² 0.720 vs -0.612; MAE 2.684 vs 6.079. This is the main linear-vs-non-linear result.
2. **Neither specified model beats persistence.** The persistence benchmark has test R² 0.932 and MAE 1.267. This is a valid and important finding: in a short, highly inertial inflation series, “last month” is hard to beat.
3. **The RF failure is an extrapolation failure, not proof that transmission is linear.** A persistence-anchored RF closes most of the gap (MAE 1.489) but still does not beat persistence.
4. **Multicollinearity limits coefficient interpretation.** Policy-rate and FX lags are highly correlated (VIF up to 47.74; condition number 221.22). The Linear Regression coefficients should be read as associations, not causal effects.
5. **The test period is a distinct regime.** Inflation fell from roughly 23.5% to 5.4% during 2024–2025, a path not represented in the 2021–2023 training range. This is a structural challenge for any model trained only on the earlier period.

**Model selection for Phase 4:** keep `linear_regression` and `random_forest_default` as the two primary models required by the brief; use `persistence` as the benchmark line and the anchored RF as a diagnostic in the narrative. Do not replace the primary models based on test-set cherry-picking.

---

## 8. Artefacts

| Artefact | Contents |
|---|---|
| `reports/model_comparison.csv` | Primary model metrics and train-test gaps |
| `reports/model_sensitivity.csv` | All variants, baselines, CV means |
| `reports/cv_results.csv` | Fold-by-fold CV dates, sizes, and metrics |
| `reports/model_tuning.csv` | 96 grid-search configurations (level and residual targets) |
| `reports/coefficients.csv` | OLS coefficients, inference, VIF |
| `reports/linear_regression_summary.txt` | Full statsmodels OLS summary |
| `reports/importances.csv` | Impurity and permutation importances |
| `data/processed/predictions.csv` | Date, actual, persistence, LR, RF predictions |
| `data/processed/predictions_sensitivity.csv` | All sensitivity predictions |
| `models/*.joblib` | Persisted LR, RF, tuned RF, anchored tuned RF |
| `models/model_metadata.json` | Features, split dates, seeds, versions, tuned parameters |

---

## 9. Phase 3 gate sign-off

- [x] Metrics table contains both primary models on the same test set.
- [x] Predictions file row count equals the test set size (24).
- [x] Coefficients and importances are recorded and readable.
- [x] Train/test gaps are reported for both primary models.
- [x] Chronological split is enforced and tested.
- [x] Cross-validation, tuning, baselines, and sensitivity checks are documented.
- [x] `pytest -q` passes (12 tests).
- [x] Outputs are reproducible across consecutive runs.
