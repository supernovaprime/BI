# Phase 4 — Evaluation and Visualisation Report

**Date:** 2026-11-20  
**Inputs:** `data/processed/predictions.csv`, `reports/model_comparison.csv`, `reports/model_sensitivity.csv`, `reports/coefficients.csv`, `reports/importances.csv`, `data/processed/cleaned_data.csv`  
**Script:** `src/evaluate.py`  
**Figures:** `reports/figures/fig1_actual_vs_predicted.png` to `reports/figures/fig7_test_error.png`  
**Status:** Phase 4 gate — passed; all required figures exist at 200 dpi, with captions and analytical narrative.

---

## 1. Evaluation setup and guardrails

- `src/evaluate.py` consumes saved Phase 3 artefacts only. It does **not** retrain, re-split, or tune any model.
- The evaluation test period is the 24 months from January 2024 to December 2025.
- The primary comparison is Linear Regression vs the default Random Forest; persistence is treated as the benchmark.
- **Materiality rule used in this report:** a difference is treated as material if it is at least **1.0 percentage point of MAE** or at least **20% relative MAE**. Smaller differences are described as marginal or not distinguishable at this sample size.
- All figures use 200 dpi, labelled axes with units, legends where needed, light grids, and titles that state the question rather than just the variable names.
- Coefficients and importances are interpreted as **associations**, not causal effects. With 33 training months and 24 test months, all performance differences carry substantial uncertainty.

### Headline metrics

| Model | Test R² | Test MAE | Test RMSE | Test MAPE |
|---|---:|---:|---:|---:|
| Persistence | 0.932 | 1.267 | 1.638 | 8.97% |
| Linear Regression | 0.720 | 2.684 | 3.328 | 20.49% |
| Random Forest (default) | -0.612 | 6.079 | 7.991 | 58.45% |

The default Random Forest is materially worse than Linear Regression (**+3.40 pp MAE**). Linear Regression is materially worse than persistence (**+1.42 pp MAE**). The persistence benchmark is therefore not a formality; it is the strongest forecast in this evaluation.

---

## 2. Figure 1 — Actual vs predicted inflation

**File:** `reports/figures/fig1_actual_vs_predicted.png`

**Caption:** Actual headline inflation and the two model predictions over the 2024–2025 test period. Linear Regression tracks the direction of disinflation with large month-to-month misses; the Random Forest remains near 22–25% while actual inflation falls to 5.4%.

**What it shows:** Actual inflation falls from 23.5% in January 2024 to 5.4% in December 2025. Linear Regression follows the broad direction but overshoots and undershoots. The Random Forest is almost flat.

**Why it looks that way:** The forest was trained on 2021–2023, when monthly inflation ranged from 7.5% to 52.1% and never stayed near 5%. Tree ensembles predict by averaging training leaf values and cannot extrapolate below the training target range. As the test target falls through 2025, the forest keeps predicting values close to its high-inflation training leaves. Linear Regression can extrapolate because it is a linear function of the lagged features, but it has no structural knowledge of the 2025 regime change.

**What it means for linear vs non-linear:** The forest does not capture the disinflation. Its apparent “non-linearity” is not an advantage here; it is an extrapolation failure. The linear model is the more useful of the two, but it still misses the timing and magnitude of the 2025 turning points. Neither model matches persistence.

---

## 3. Figure 2 — Random Forest feature importance

**File:** `reports/figures/fig2_rf_feature_importance.png`

**Caption:** Random Forest impurity importance (left) and test-set permutation importance (right). Persistence dominates both panels; the FX and policy-rate features contribute little on held-out data.

**What it shows:** `inflation_lag1` accounts for 0.68 of impurity importance. `usd_ghs_lag3` is second at 0.17, followed by `usd_ghs_lag1` (0.09) and `policy_rate_lag1` (0.05). On the test set, permuting `inflation_lag1` raises MAE by about 0.27 pp; the other features move MAE by less than 0.03 pp, and the three-month FX lag is slightly negative.

**Why it looks that way:** Inflation is highly persistent, so almost any tree ensemble will split first on last month’s inflation. The FX and policy-rate lags are correlated with each other and with the training-period inflation path, so the forest can use them as proxies during training. That does not mean they carry stable out-of-sample information.

**What it means for linear vs non-linear:** The non-linear model’s importance ranking is dominated by persistence, not by a stable policy-rate or exchange-rate transmission channel. The small held-out permutation effects reinforce the conclusion that the RF’s extra flexibility is not buying better forecasts. The large train permutation values (not shown) versus the small test values are also consistent with overfitting.

---

## 4. Figure 3 — Correlation heatmap

**File:** `reports/figures/fig3_correlation_heatmap.png`

**Caption:** Pairwise correlations among inflation, its lag, the policy-rate lag, and the FX lags. Inflation is almost perfectly correlated with its own lag (0.98); policy-rate and FX lags are strongly correlated with each other (0.79–0.92).

**What it shows:** The target correlates 0.98 with `inflation_lag1`, 0.54 with `policy_rate_lag1`, 0.21 with `usd_ghs_lag1`, and 0.11 with `usd_ghs_lag3`. The policy-rate lag correlates 0.81 with one-month FX and 0.79 with three-month FX. The two FX lags correlate 0.92.

**Why it looks that way:** Tightening and exchange-rate depreciation overlapped during 2022–2024, and the monthly lags smooth the same underlying sequence. This is genuine macro co-movement, but it is also severe multicollinearity for a regression with only 33 observations.

**What it means for linear vs non-linear:** Individual Linear Regression coefficients for policy rate and FX are not stable or precisely estimated (VIF up to 47.7; condition number 221.2). The forest is also free to choose among correlated proxies, which helps explain why its importance ranking does not translate into better test accuracy. The evidence cannot support a clean “policy rate does X, FX does Y” claim.

---

## 5. Figure 4 — Linear Regression residuals

**File:** `reports/figures/fig4_lr_residuals.png`

**Caption:** Linear Regression residuals (actual minus predicted) against predicted inflation, coloured by test year. Residuals are not random: the model under-predicts in parts of 2024 and mid-2025, then over-predicts in late 2025.

**What it shows:** In 2024 the residuals range from -2.60 to +5.06 pp (mean +0.23). In 2025 they range from -6.87 to +6.88 pp (mean -1.61). The largest positive residual is July 2025 (+6.88 pp), when the model predicted 5.32% and actual inflation was 12.2%. The largest negative residual is October 2025 (-6.87 pp), when the model predicted 14.97% and actual inflation was 8.1%.

**Why it looks that way:** The linear model is fitting an average relationship from a high-and-volatile inflation regime. When the 2025 disinflation accelerates, the model’s lagged FX and policy inputs imply a different path than the one that actually occurred. The residual sign flips as the model over- and under-reacts to the same turning point.

**What it means for linear vs non-linear:** Residual structure is evidence of misspecification or a structural break, not proof that a non-linear model would fix it. The Random Forest does not fix it; it fails more severely. The honest conclusion is that neither model captures the 2025 regime change, and the linear model’s residual pattern is a warning against over-interpreting its coefficients.

---

## 6. Figure 5 — Macro context, 2021–2025

**File:** `reports/figures/fig5_context_trends.png`

**Caption:** Inflation, the policy rate, and USD/GHS over 2021–2025, with the 2024–2025 test period shaded. Inflation peaks at 52.1% in December 2022; the policy rate reaches 30.0% in July 2023; USD/GHS peaks at 15.99 in October 2024 and then declines through 2025.

**What it shows:** The training period contains the inflation surge, aggressive policy tightening, and the FX peak. The test period contains the disinflation and the cedi recovery. The test period is not a random sample of the training regime; it is a distinct phase of the macro cycle.

**Why it looks that way:** Ghana’s 2021–2025 episode combines a large inflation shock, policy tightening, and a subsequent exchange-rate reversal. The monthly averages and month-end policy alignment smooth some of the timing, but the broad sequence is visible.

**What it means for linear vs non-linear:** The evaluation is a test of extrapolation across regimes, not a test of interpolation within a stable regime. That makes the RF’s inability to extrapolate especially damaging and makes the linear model’s residual swing unsurprising. It also means the comparison should be read as evidence about this specific episode, not as a universal test of linearity.

---

## 7. Figure 6 — Inflation vs lagged policy rate and FX

**File:** `reports/figures/fig6_lagged_scatter.png`

**Caption:** Inflation against the one-month-lagged policy rate (left) and one-month-lagged USD/GHS (right), split into training and test periods. Test observations sit at high policy rates and high FX levels but much lower inflation than the training cloud.

**What it shows:** The training cloud spans high inflation with high policy rates and high FX. The test observations occupy the high-policy/high-FX region but at 5–26% inflation. The all-data OLS fit lines are not representative of the test cloud.

**Why it looks that way:** The test period combines the lagged effects of earlier tightening and FX depreciation with a sharp disinflation that is not explained by those lagged levels alone. Omitted factors such as global food and fuel prices, fiscal policy, and expectations are plausible contributors.

**What it means for linear vs non-linear:** The test data are outside the training support. A tree model cannot extrapolate there, and a linear model is forced to extrapolate a relationship estimated in a different regime. This is the core reason both models struggle. It is also why the persistence benchmark is so strong: it carries the current disinflation state forward without estimating a cross-regime relationship.

---

## 8. Figure 7 — Test error comparison

**File:** `reports/figures/fig7_test_error.png`

**Caption:** Test MAE and RMSE for persistence, Linear Regression, and the default Random Forest. Persistence has the lowest error on both metrics; the forest has the highest.

**What it shows:** Persistence: MAE 1.27 pp, RMSE 1.64 pp. Linear Regression: MAE 2.68 pp, RMSE 3.33 pp. Random Forest: MAE 6.08 pp, RMSE 7.99 pp.

**Why it looks that way:** Persistence is hard to beat in a persistent monthly inflation series, especially when the test period is a sustained disinflation. The linear model adds estimation noise without enough signal. The forest adds overfitting and extrapolation failure.

**What it means for linear vs non-linear:** The error ranking is unambiguous at the observed scale. The RF is materially worse than the linear model, and the linear model is materially worse than persistence. There is no evidence that the non-linear model improves forecast accuracy in this sample.

---

## 9. Synthesis — linear or non-linear?

**Evidence-based verdict:** the data **do not support a material non-linear advantage** in this sample. The linear model is the better of the two specified models, but persistence is the strongest forecast.

The reasoning is:

1. **Linear Regression beats the default Random Forest by a material margin.** Test MAE is 2.684 vs 6.079 pp (difference 3.40 pp; the forest error is about 126% higher). Test R² is 0.720 vs -0.612.
2. **The forest’s failure is an extrapolation failure.** It predicts 22–25% throughout 2025 while actual inflation falls to 5.4%. A persistence-anchored RF closes most of the gap (test MAE 1.489), which shows that the problem is the level-target extrapolation, not the absence of a non-linear signal.
3. **Even the anchored RF does not beat persistence.** Its MAE is 1.489 vs 1.267 for persistence (difference 0.22 pp, about 17.5% relative), below the materiality threshold. The same is true for the linear model, which is 1.42 pp worse than persistence.
4. **The test period is a structural break, not a clean out-of-sample draw.** Inflation falls through a range that the training data never visit. This limits any claim about linearity versus non-linearity and makes the persistence benchmark especially strong.

**Claim for the report:** “During Ghana’s 2024–2025 disinflation, the evidence does not show a material non-linear advantage in predicting headline inflation. The linear model outperformed the default Random Forest, but neither model beat a simple persistence benchmark; the dominant pattern is inflation persistence plus a structural regime shift that the lagged policy-rate and FX features do not fully capture.”

This is a finding, not a failure. The comparison still answers the research question: the data are more consistent with a persistence-dominated, approximately linear relationship than with a materially superior non-linear transmission channel.

---

## 10. Limitations and interpretation guardrails

- **Small sample:** 33 training months and 24 test months. MAE and R² differences have wide uncertainty; the figures show the whole test path rather than only aggregate scores.
- **Structural break:** the test period is a disinflation regime not represented in training. This is the central evaluation challenge.
- **Omitted variables:** global food and fuel prices, fiscal policy, expectations, and supply shocks are not in the feature set.
- **Multicollinearity:** policy-rate and FX lags correlate at 0.79–0.92; coefficients are associations, not causal effects.
- **Measurement/aggregation:** monthly FX averages and month-end policy-rate alignment smooth timing; the IMF-vintage CPI series differs slightly from GSS headline figures.
- **Model scope:** no hyperparameter tuning was allowed to use the test set; the primary models remain the brief’s Linear Regression and default Random Forest. Anchored RF is a diagnostic, not a replacement.
- **Materiality:** a 1.0 pp MAE difference (or 20% relative) is treated as material; smaller differences are not over-interpreted.

---

## 11. Figure manifest

| Figure | File | Purpose |
|---|---|---|
| Figure 1 | `reports/figures/fig1_actual_vs_predicted.png` | Actual vs LR vs RF over the test period |
| Figure 2 | `reports/figures/fig2_rf_feature_importance.png` | RF impurity and permutation importance |
| Figure 3 | `reports/figures/fig3_correlation_heatmap.png` | Feature-target correlations and multicollinearity |
| Figure 4 | `reports/figures/fig4_lr_residuals.png` | LR residual structure |
| Figure 5 | `reports/figures/fig5_context_trends.png` | Macro context, 2021–2025 |
| Figure 6 | `reports/figures/fig6_lagged_scatter.png` | Inflation vs lagged policy rate and FX, train vs test |
| Figure 7 | `reports/figures/fig7_test_error.png` | Test MAE/RMSE comparison |

The machine-readable manifest is `reports/phase4_figure_manifest.csv`.

---

## 12. Phase 4 gate sign-off

- [x] Three required figures (plus four extras) exist and open correctly.
- [x] Every figure has a title, labelled axes with units, legend where needed, and a light grid.
- [x] Every figure is saved at 200 dpi in `reports/figures/`.
- [x] Each figure has a caption and a what/why/meaning narrative.
- [x] The synthesis explicitly answers the research question with evidence.
- [x] Coefficients are framed as associations, not causal effects.
- [x] Small-sample uncertainty is stated.
- [x] “Materially better” is defined with a concrete threshold and MAE differences.
- [x] `src/evaluate.py` consumes saved artefacts and does not retrain.
- [x] `tests/test_evaluate.py` verifies the 24-row test coverage, cleaned-data columns, manifest completeness, and report-quality figure DPI/size. Phase 1–4 tests: **17 passed**; with the optional Phase 5 dashboard tests the current suite is **23 passed**.

**Verification command:** `pytest -q` (from the project root, using `.venv/bin/python -m pytest -q`).
