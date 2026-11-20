import matplotlib

matplotlib.use("Agg")

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

import config as cfg

COLORS = {
    "actual": "#111111",
    "linear_regression": "#1f77b4",
    "random_forest": "#d62728",
    "persistence": "#7f7f7f",
    "train": "#2a6fbb",
    "test": "#c0392b",
    "accent": "#2ca02c",
}

DISPLAY_NAMES = {
    "linear_regression": "Linear Regression",
    "random_forest_default": "Random Forest",
    "random_forest_shallow": "Random Forest (shallow)",
    "random_forest_cv_tuned": "Random Forest (CV-tuned)",
    "random_forest_anchored_default": "Anchored RF",
    "random_forest_anchored_cv_tuned": "Anchored RF (CV-tuned)",
    "persistence": "Persistence",
    "train_mean": "Train mean",
}


def configure_style() -> None:
    plt.style.use("seaborn-v0_8-whitegrid")
    plt.rcParams.update(
        {
            "figure.dpi": 200,
            "savefig.dpi": 200,
            "font.size": 10,
            "axes.titlesize": 12.5,
            "axes.titleweight": "bold",
            "axes.labelsize": 10,
            "axes.edgecolor": "#4d4d4d",
            "axes.linewidth": 0.8,
            "xtick.labelsize": 9,
            "ytick.labelsize": 9,
            "legend.fontsize": 9,
            "grid.color": "#d9d9d9",
            "grid.alpha": 0.55,
            "grid.linewidth": 0.7,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "savefig.facecolor": "white",
            "savefig.bbox": "tight",
        }
    )


def load_artefacts() -> dict[str, pd.DataFrame]:
    required = {
        "predictions": cfg.DATA_PROCESSED / "predictions.csv",
        "predictions_sensitivity": cfg.DATA_PROCESSED / "predictions_sensitivity.csv",
        "comparison": cfg.REPORTS / "model_comparison.csv",
        "sensitivity": cfg.REPORTS / "model_sensitivity.csv",
        "coefficients": cfg.REPORTS / "coefficients.csv",
        "importances": cfg.REPORTS / "importances.csv",
        "cleaned": cfg.DATA_PROCESSED / "cleaned_data.csv",
    }
    missing = [str(path) for path in required.values() if not path.exists()]
    if missing:
        raise FileNotFoundError(f"Missing Phase 3 artefacts: {missing}")

    predictions = pd.read_csv(required["predictions"], parse_dates=["date"])
    predictions_sensitivity = pd.read_csv(
        required["predictions_sensitivity"], parse_dates=["date"]
    )
    comparison = pd.read_csv(required["comparison"])
    sensitivity = pd.read_csv(required["sensitivity"])
    coefficients = pd.read_csv(required["coefficients"])
    importances = pd.read_csv(required["importances"])
    cleaned = pd.read_csv(required["cleaned"], parse_dates=["date"])

    prediction_columns = [
        "date",
        "actual",
        "persistence_pred",
        "linear_regression_pred",
        "random_forest_pred",
    ]
    missing_columns = [
        column for column in prediction_columns if column not in predictions.columns
    ]
    if missing_columns:
        raise ValueError(f"predictions.csv is missing columns: {missing_columns}")
    if predictions["date"].duplicated().any():
        raise ValueError("predictions.csv contains duplicate dates")
    if predictions[prediction_columns].isna().any().any():
        raise ValueError("predictions.csv contains missing values")
    if predictions["date"].min() < pd.Timestamp(cfg.TEST_START):
        raise ValueError("predictions.csv contains dates before TEST_START")
    if len(predictions) != 24:
        raise ValueError(f"Expected 24 test predictions, found {len(predictions)}")

    required_features = [cfg.TARGET] + cfg.FEATURES
    missing_features = [
        column for column in required_features if column not in cleaned.columns
    ]
    if missing_features:
        raise ValueError(f"cleaned_data.csv is missing columns: {missing_features}")

    return {
        "predictions": predictions,
        "predictions_sensitivity": predictions_sensitivity,
        "comparison": comparison,
        "sensitivity": sensitivity,
        "coefficients": coefficients,
        "importances": importances,
        "cleaned": cleaned,
    }


def save_figure(fig: plt.Figure, destination) -> None:
    fig.savefig(destination, dpi=200, bbox_inches="tight")
    plt.close(fig)


def figure_1_actual_vs_predicted(
    predictions: pd.DataFrame,
    comparison: pd.DataFrame,
    destination,
) -> None:
    metrics = comparison.set_index("model")
    fig, ax = plt.subplots(figsize=(10.5, 5.4))

    ax.plot(
        predictions["date"],
        predictions["actual"],
        label="Actual inflation",
        color=COLORS["actual"],
        linewidth=2.4,
        marker="o",
        markersize=4,
        zorder=4,
    )
    ax.plot(
        predictions["date"],
        predictions["linear_regression_pred"],
        label=(
            "Linear Regression "
            f"(MAE {metrics.loc['linear_regression', 'mae_test']:.2f} pp)"
        ),
        color=COLORS["linear_regression"],
        linewidth=1.9,
        marker="s",
        markersize=3.5,
        zorder=3,
    )
    ax.plot(
        predictions["date"],
        predictions["random_forest_pred"],
        label=(
            "Random Forest "
            f"(MAE {metrics.loc['random_forest_default', 'mae_test']:.2f} pp)"
        ),
        color=COLORS["random_forest"],
        linewidth=1.9,
        marker="^",
        markersize=3.8,
        zorder=2,
    )

    ax.set_title(
        "Actual vs predicted inflation, 2024–2025: the forest misses the disinflation"
    )
    ax.set_ylabel("Headline inflation, y/y (percentage points)")
    ax.set_xlabel("Test month")
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
    ax.grid(True)
    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.22),
        ncol=3,
        frameon=False,
    )
    ax.margins(x=0.02)
    fig.tight_layout()
    save_figure(fig, destination)


def figure_2_rf_importance(importances: pd.DataFrame, destination) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.9), constrained_layout=True)

    impurity = importances.sort_values("importance_impurity", ascending=True)
    bars = axes[0].barh(
        impurity["feature"],
        impurity["importance_impurity"],
        color=COLORS["linear_regression"],
        alpha=0.9,
    )
    for bar, value in zip(bars, impurity["importance_impurity"]):
        axes[0].text(
            value + 0.012,
            bar.get_y() + bar.get_height() / 2,
            f"{value:.2f}",
            va="center",
            fontsize=8.5,
        )
    axes[0].set_title("Training impurity importance")
    axes[0].set_xlabel("Impurity importance (unitless)")
    axes[0].set_ylabel("")
    axes[0].set_xlim(0, max(impurity["importance_impurity"]) * 1.18)

    permutation = importances.sort_values(
        "permutation_mae_test_mean", ascending=True
    )
    axes[1].barh(
        permutation["feature"],
        permutation["permutation_mae_test_mean"],
        xerr=permutation["permutation_mae_test_std"],
        color=COLORS["random_forest"],
        alpha=0.85,
        capsize=3,
        error_kw={"elinewidth": 0.9, "ecolor": "#4d4d4d"},
    )
    axes[1].axvline(0, color="#111111", linewidth=0.8)
    axes[1].set_title("Test permutation importance")
    axes[1].set_xlabel("Increase in test MAE when permuted (pp)")
    axes[1].set_ylabel("")
    max_extent = max(
        permutation["permutation_mae_test_mean"]
        + permutation["permutation_mae_test_std"]
    )
    min_extent = min(
        permutation["permutation_mae_test_mean"]
        - permutation["permutation_mae_test_std"]
    )
    axes[1].set_xlim(min_extent - 0.04, max_extent + 0.04)

    fig.suptitle(
        "Random Forest importance: persistence dominates; held-out FX and policy effects are small",
        fontsize=12.5,
        fontweight="bold",
    )
    fig.text(
        0.5,
        -0.04,
        "Permutation estimates use 24 test months and 30 repeats; small values are noisy.",
        ha="center",
        fontsize=8.5,
        color="#555555",
    )
    save_figure(fig, destination)


def figure_3_correlation_heatmap(cleaned: pd.DataFrame, destination) -> None:
    order = [
        cfg.TARGET,
        "inflation_lag1",
        "policy_rate_lag1",
        "usd_ghs_lag1",
        "usd_ghs_lag3",
    ]
    correlation = cleaned[order].corr()
    fig, ax = plt.subplots(figsize=(7.6, 6.1))
    sns.heatmap(
        correlation,
        annot=True,
        fmt=".2f",
        cmap="coolwarm",
        vmin=-1,
        vmax=1,
        square=True,
        linewidths=0.6,
        linecolor="white",
        cbar_kws={"label": "Pearson correlation"},
        ax=ax,
    )
    ax.set_title(
        "Feature-target correlations: strong persistence and policy-rate/FX multicollinearity"
    )
    ax.set_xticklabels(ax.get_xticklabels(), rotation=45, ha="right")
    ax.set_yticklabels(ax.get_yticklabels(), rotation=0)
    fig.text(
        0.5,
        -0.04,
        "Policy-rate and FX lags correlate at 0.81–0.92; VIF reaches 47.7.",
        ha="center",
        fontsize=8.5,
        color="#555555",
    )
    fig.tight_layout()
    save_figure(fig, destination)


def figure_4_lr_residuals(predictions: pd.DataFrame, destination) -> None:
    frame = predictions.copy()
    frame["residual"] = frame["actual"] - frame["linear_regression_pred"]
    frame["year"] = frame["date"].dt.year

    fig, ax = plt.subplots(figsize=(8.8, 5.2))
    for year, color, marker in [
        (2024, COLORS["train"], "o"),
        (2025, COLORS["test"], "s"),
    ]:
        subset = frame[frame["year"] == year]
        ax.scatter(
            subset["linear_regression_pred"],
            subset["residual"],
            label=str(year),
            color=color,
            marker=marker,
            s=58,
            alpha=0.9,
            edgecolor="white",
            linewidth=0.7,
            zorder=3,
        )

    ax.axhline(0, color="#111111", linewidth=0.9, zorder=1)

    ax.set_title(
        "Linear Regression residuals swing with the 2025 disinflation"
    )
    ax.set_xlabel("Predicted inflation (percentage points)")
    ax.set_ylabel("Residual: actual minus predicted (percentage points)")
    ax.legend(title="Test year", loc="upper right", frameon=True)
    ax.text(
        0.02,
        0.98,
        "Positive: under-prediction\nNegative: over-prediction",
        transform=ax.transAxes,
        va="top",
        fontsize=8.8,
        bbox={
            "boxstyle": "round,pad=0.35",
            "facecolor": "white",
            "edgecolor": "#bdbdbd",
            "alpha": 0.9,
        },
    )
    ax.grid(True)
    fig.tight_layout()
    save_figure(fig, destination)


def figure_5_context_trends(cleaned: pd.DataFrame, destination) -> None:
    fig, ax_left = plt.subplots(figsize=(10.8, 5.4))
    ax_right = ax_left.twinx()

    line_inflation = ax_left.plot(
        cleaned["date"],
        cleaned[cfg.TARGET],
        label="Inflation (left)",
        color=COLORS["actual"],
        linewidth=2.1,
    )[0]
    line_policy = ax_left.plot(
        cleaned["date"],
        cleaned["policy_rate"],
        label="Policy rate (left)",
        color=COLORS["linear_regression"],
        linewidth=1.8,
    )[0]
    line_fx = ax_right.plot(
        cleaned["date"],
        cleaned["usd_ghs"],
        label="USD/GHS (right)",
        color=COLORS["accent"],
        linewidth=1.8,
        linestyle="--",
    )[0]

    test_start = pd.Timestamp(cfg.TEST_START)
    ax_left.axvline(test_start, color="#666666", linestyle=":", linewidth=1.1)
    ax_left.text(
        test_start,
        ax_left.get_ylim()[1] * 0.97,
        " Test period",
        fontsize=8.5,
        color="#555555",
        va="top",
    )
    ax_left.axvspan(test_start, cleaned["date"].max(), color="#808080", alpha=0.07)

    ax_left.set_title(
        "Ghana macro context, 2021–2025: inflation, policy rate, and USD/GHS"
    )
    ax_left.set_xlabel("Month")
    ax_left.set_ylabel("Inflation / policy rate (percentage points)")
    ax_right.set_ylabel("USD/GHS (GHS per USD)")
    ax_left.set_xlim(cleaned["date"].min(), cleaned["date"].max())
    ax_left.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1]))
    ax_left.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    plt.setp(ax_left.get_xticklabels(), rotation=45, ha="right")
    ax_left.grid(True)
    ax_right.grid(False)

    lines = [line_inflation, line_policy, line_fx]
    labels = [line.get_label() for line in lines]
    ax_left.legend(lines, labels, loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=3, frameon=False)
    fig.tight_layout()
    save_figure(fig, destination)


def figure_6_lagged_scatter(cleaned: pd.DataFrame, destination) -> None:
    frame = cleaned.copy()
    frame["period"] = np.where(
        frame["date"] < pd.Timestamp(cfg.TEST_START), "Train (2021–2023)", "Test (2024–2025)"
    )

    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.9), constrained_layout=True)
    panels = [
        (
            "policy_rate_lag1",
            "Policy rate, lagged one month (percentage points)",
            "Inflation vs lagged policy rate",
        ),
        (
            "usd_ghs_lag1",
            "USD/GHS, lagged one month (GHS per USD)",
            "Inflation vs lagged USD/GHS",
        ),
    ]
    for ax, (column, x_label, panel_title) in zip(axes, panels):
        for period, color, marker in [
            ("Train (2021–2023)", COLORS["train"], "o"),
            ("Test (2024–2025)", COLORS["test"], "s"),
        ]:
            subset = frame[frame["period"] == period]
            ax.scatter(
                subset[column],
                subset[cfg.TARGET],
                label=period,
                color=color,
                marker=marker,
                s=48,
                alpha=0.82,
                edgecolor="white",
                linewidth=0.6,
                zorder=3,
            )

        slope, intercept = np.polyfit(frame[column], frame[cfg.TARGET], 1)
        x_values = np.linspace(frame[column].min(), frame[column].max(), 100)
        ax.plot(
            x_values,
            slope * x_values + intercept,
            color="#555555",
            linestyle="--",
            linewidth=1.2,
            label="OLS fit (all data)",
            zorder=2,
        )

        ax.set_title(panel_title)
        ax.set_xlabel(x_label)
        ax.set_ylabel("Inflation, y/y (percentage points)")
        ax.grid(True)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="lower center",
        bbox_to_anchor=(0.5, -0.06),
        ncol=3,
        frameon=False,
    )
    fig.suptitle(
        "Inflation vs lagged policy rate and FX: the test period lies outside the training cloud",
        fontsize=12.5,
        fontweight="bold",
    )
    save_figure(fig, destination)


def figure_7_test_error(comparison: pd.DataFrame, destination) -> None:
    order = ["persistence", "linear_regression", "random_forest_default"]
    frame = comparison.set_index("model").loc[order].reset_index()
    labels = [DISPLAY_NAMES[model] for model in frame["model"]]
    x = np.arange(len(frame))
    width = 0.36

    fig, ax = plt.subplots(figsize=(9.2, 4.9))
    bars_mae = ax.bar(
        x - width / 2,
        frame["mae_test"],
        width,
        label="MAE",
        color=COLORS["linear_regression"],
        alpha=0.9,
    )
    bars_rmse = ax.bar(
        x + width / 2,
        frame["rmse_test"],
        width,
        label="RMSE",
        color=COLORS["random_forest"],
        alpha=0.85,
    )

    for bars in [bars_mae, bars_rmse]:
        for bar in bars:
            height = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                height + 0.12,
                f"{height:.2f}",
                ha="center",
                va="bottom",
                fontsize=8.5,
            )

    ax.set_title(
        "Test error by model: the default forest is far behind the linear model and persistence"
    )
    ax.set_xlabel("Model")
    ax.set_ylabel("Test error (percentage points)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.legend(frameon=True)
    ax.grid(True, axis="y")
    fig.tight_layout()
    save_figure(fig, destination)


def write_manifest(destination, figures: list[dict[str, str]]) -> None:
    pd.DataFrame(figures).to_csv(destination, index=False)


def main() -> None:
    configure_style()
    cfg.FIGURES.mkdir(parents=True, exist_ok=True)

    artefacts = load_artefacts()
    predictions = artefacts["predictions"]
    comparison = artefacts["comparison"]
    importances = artefacts["importances"]
    cleaned = artefacts["cleaned"]

    figures = [
        {
            "figure": "Figure 1",
            "filename": "fig1_actual_vs_predicted.png",
            "description": "Actual, Linear Regression, and Random Forest inflation over the test period.",
        },
        {
            "figure": "Figure 2",
            "filename": "fig2_rf_feature_importance.png",
            "description": "Random Forest impurity and test permutation importance.",
        },
        {
            "figure": "Figure 3",
            "filename": "fig3_correlation_heatmap.png",
            "description": "Pairwise correlations among the target and lagged features.",
        },
        {
            "figure": "Figure 4",
            "filename": "fig4_lr_residuals.png",
            "description": "Linear Regression residuals vs predicted inflation in the test period.",
        },
        {
            "figure": "Figure 5",
            "filename": "fig5_context_trends.png",
            "description": "Inflation, policy rate, and USD/GHS over 2021–2025.",
        },
        {
            "figure": "Figure 6",
            "filename": "fig6_lagged_scatter.png",
            "description": "Inflation vs lagged policy rate and USD/GHS, split into train and test.",
        },
        {
            "figure": "Figure 7",
            "filename": "fig7_test_error.png",
            "description": "Test MAE and RMSE for persistence, Linear Regression, and Random Forest.",
        },
    ]

    figure_1_actual_vs_predicted(
        predictions,
        comparison,
        cfg.FIGURES / "fig1_actual_vs_predicted.png",
    )
    figure_2_rf_importance(
        importances,
        cfg.FIGURES / "fig2_rf_feature_importance.png",
    )
    figure_3_correlation_heatmap(
        cleaned,
        cfg.FIGURES / "fig3_correlation_heatmap.png",
    )
    figure_4_lr_residuals(
        predictions,
        cfg.FIGURES / "fig4_lr_residuals.png",
    )
    figure_5_context_trends(
        cleaned,
        cfg.FIGURES / "fig5_context_trends.png",
    )
    figure_6_lagged_scatter(
        cleaned,
        cfg.FIGURES / "fig6_lagged_scatter.png",
    )
    figure_7_test_error(
        comparison,
        cfg.FIGURES / "fig7_test_error.png",
    )

    write_manifest(cfg.REPORTS / "phase4_figure_manifest.csv", figures)

    print(f"Predictions used: {len(predictions)} test months")
    print(f"Figures written to: {cfg.FIGURES}")
    for figure in figures:
        print(f"- {figure['figure']}: {cfg.FIGURES / figure['filename']}")
    print(f"- Manifest: {cfg.REPORTS / 'phase4_figure_manifest.csv'}")


if __name__ == "__main__":
    main()
