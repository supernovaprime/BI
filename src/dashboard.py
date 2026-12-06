import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import config as cfg

COLORS = {
    "actual": "#111111",
    "linear_regression": "#1f77b4",
    "random_forest": "#d62728",
    "persistence": "#7f7f7f",
    "usd_ghs": "#2ca02c",
    "accent": "#2ca02c",
    "test_band": "#808080",
}

DISPLAY_NAMES = {
    "persistence": "Persistence",
    "linear_regression": "Linear Regression",
    "random_forest_default": "Random Forest",
}

MODEL_ORDER = ["persistence", "linear_regression", "random_forest_default"]

REQUIRED_FILES = {
    "cleaned": cfg.DATA_PROCESSED / "cleaned_data.csv",
    "predictions": cfg.DATA_PROCESSED / "predictions.csv",
    "comparison": cfg.REPORTS / "model_comparison.csv",
    "importance": cfg.REPORTS / "importances.csv",
}

TABLE_STYLE = """
<style>
.dashboard-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.88rem;
}
.dashboard-table th {
    text-align: left;
    padding: 0.45rem 0.55rem;
    border-bottom: 2px solid #d0d0d0;
    background: #f7f7f7;
}
.dashboard-table td {
    padding: 0.42rem 0.55rem;
    border-bottom: 1px solid #ededed;
}
.dashboard-table tr:hover td { background: #f5f9ff; }
</style>
"""


def configure_style() -> None:
    plt.style.use("seaborn-v0_8-whitegrid")
    plt.rcParams.update(
        {
            "figure.dpi": 130,
            "savefig.dpi": 200,
            "font.size": 10,
            "axes.titlesize": 12,
            "axes.titleweight": "bold",
            "axes.labelsize": 9.5,
            "axes.edgecolor": "#4d4d4d",
            "axes.linewidth": 0.8,
            "xtick.labelsize": 8.5,
            "ytick.labelsize": 8.5,
            "legend.fontsize": 8.5,
            "grid.color": "#d9d9d9",
            "grid.alpha": 0.55,
            "grid.linewidth": 0.7,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
        }
    )


def load_data() -> dict[str, pd.DataFrame]:
    missing = [str(path) for path in REQUIRED_FILES.values() if not path.exists()]
    if missing:
        raise FileNotFoundError(f"Missing dashboard inputs: {missing}")

    cleaned = pd.read_csv(REQUIRED_FILES["cleaned"], parse_dates=["date"])
    predictions = pd.read_csv(REQUIRED_FILES["predictions"], parse_dates=["date"])
    comparison = pd.read_csv(REQUIRED_FILES["comparison"])
    importance = pd.read_csv(REQUIRED_FILES["importance"])

    if cleaned.empty:
        raise ValueError("cleaned_data.csv is empty")
    if len(predictions) != 24:
        raise ValueError(f"Expected 24 test predictions, found {len(predictions)}")
    if comparison.empty or importance.empty:
        raise ValueError("Model comparison or importance artefacts are empty")

    return {
        "cleaned": cleaned,
        "predictions": predictions,
        "comparison": comparison,
        "importance": importance,
    }


def filter_period(frame: pd.DataFrame, start, end) -> pd.DataFrame:
    start_ts = pd.Timestamp(start)
    end_ts = pd.Timestamp(end)
    if start_ts > end_ts:
        raise ValueError("start must be before end")
    mask = (frame["date"] >= start_ts) & (frame["date"] <= end_ts)
    return frame.loc[mask].copy()


def latest_values(frame: pd.DataFrame) -> dict[str, float]:
    latest = frame.sort_values("date").iloc[-1]
    return {
        "date": latest["date"],
        "inflation": float(latest[cfg.TARGET]),
        "policy_rate": float(latest["policy_rate"]),
        "usd_ghs": float(latest["usd_ghs"]),
    }


def monthly_change(frame: pd.DataFrame, column: str) -> float:
    series = frame.sort_values("date")[column]
    if len(series) < 2:
        return 0.0
    return float(series.iloc[-1] - series.iloc[-2])


def format_table(frame: pd.DataFrame) -> str:
    return frame.to_html(
        index=False,
        border=0,
        classes="dashboard-table",
        escape=False,
        na_rep="—",
        float_format=lambda value: f"{value:,.2f}",
    )


def macro_figure(frame: pd.DataFrame, test_start=None) -> plt.Figure:
    fig, ax_left = plt.subplots(figsize=(11.2, 4.7))
    ax_right = ax_left.twinx()

    line_inflation = ax_left.plot(
        frame["date"],
        frame[cfg.TARGET],
        color=COLORS["actual"],
        linewidth=2.2,
        label="Inflation (left)",
        zorder=4,
    )[0]
    line_policy = ax_left.plot(
        frame["date"],
        frame["policy_rate"],
        color=COLORS["linear_regression"],
        linewidth=1.8,
        label="Policy rate (left)",
        zorder=3,
    )[0]
    line_fx = ax_right.plot(
        frame["date"],
        frame["usd_ghs"],
        color=COLORS["usd_ghs"],
        linewidth=1.8,
        linestyle="--",
        label="USD/GHS (right)",
        zorder=3,
    )[0]

    start = frame["date"].min()
    end = frame["date"].max()
    if test_start is not None:
        test_start_ts = pd.Timestamp(test_start)
        if end >= test_start_ts:
            shade_start = max(start, test_start_ts)
            ax_left.axvspan(
                shade_start,
                end,
                color=COLORS["test_band"],
                alpha=0.07,
                zorder=0,
            )
            if start < test_start_ts:
                ax_left.axvline(
                    test_start_ts,
                    color="#555555",
                    linestyle=":",
                    linewidth=1.0,
                    zorder=1,
                )
                if len(frame) < 30:
                    ax_left.text(
                        test_start_ts,
                        ax_left.get_ylim()[1] * 0.97,
                        " test",
                        fontsize=8,
                        color="#555555",
                        va="top",
                    )

    span_days = max((end - start).days, 1)
    if span_days <= 400:
        ax_left.xaxis.set_major_locator(mdates.MonthLocator(interval=1))
    elif span_days <= 800:
        ax_left.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
    else:
        ax_left.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 7]))

    ax_left.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    plt.setp(ax_left.get_xticklabels(), rotation=45, ha="right")
    ax_left.set_xlim(start, end)
    ax_left.set_xlabel("Month")
    ax_left.set_ylabel("Inflation / policy rate (percentage points)")
    ax_right.set_ylabel("USD/GHS (GHS per USD)")
    ax_left.set_title(
        "Ghana macro context: inflation, policy rate, and USD/GHS"
    )
    ax_left.grid(True)
    ax_right.grid(False)

    handles = [line_inflation, line_policy, line_fx]
    labels = [line.get_label() for line in handles]
    ax_left.legend(
        handles,
        labels,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.24),
        ncol=3,
        frameon=False,
    )
    fig.tight_layout()
    return fig


def comparison_figure(comparison: pd.DataFrame) -> plt.Figure:
    frame = comparison.set_index("model").loc[MODEL_ORDER].reset_index()
    labels = [DISPLAY_NAMES[model] for model in frame["model"]]
    x = np.arange(len(frame))
    width = 0.36

    fig, ax = plt.subplots(figsize=(9.2, 4.5))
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

    for bars in (bars_mae, bars_rmse):
        for bar in bars:
            height = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                height + 0.12,
                f"{height:.2f}",
                ha="center",
                va="bottom",
                fontsize=8,
            )

    ax.set_title("Test error by model: persistence remains the benchmark")
    ax.set_xlabel("Model")
    ax.set_ylabel("Test error (percentage points)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.legend(frameon=True)
    ax.grid(True, axis="y")
    fig.tight_layout()
    return fig


def importance_figure(importance: pd.DataFrame) -> plt.Figure:
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.6), constrained_layout=True)

    impurity = importance.sort_values("importance_impurity", ascending=True)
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
            fontsize=8,
        )
    axes[0].set_title("Training impurity importance")
    axes[0].set_xlabel("Impurity importance (unitless)")
    axes[0].set_xlim(0, max(impurity["importance_impurity"]) * 1.18)

    permutation = importance.sort_values(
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
        fontsize=12,
        fontweight="bold",
    )
    return fig


def prediction_figure(
    predictions: pd.DataFrame, show_persistence: bool = True
) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(11.2, 4.7))
    ax.plot(
        predictions["date"],
        predictions["actual"],
        color=COLORS["actual"],
        linewidth=2.4,
        marker="o",
        markersize=3.8,
        label="Actual",
        zorder=4,
    )
    ax.plot(
        predictions["date"],
        predictions["linear_regression_pred"],
        color=COLORS["linear_regression"],
        linewidth=1.8,
        marker="s",
        markersize=3.2,
        label="Linear Regression",
        zorder=3,
    )
    ax.plot(
        predictions["date"],
        predictions["random_forest_pred"],
        color=COLORS["random_forest"],
        linewidth=1.8,
        marker="^",
        markersize=3.4,
        label="Random Forest",
        zorder=2,
    )
    if show_persistence:
        ax.plot(
            predictions["date"],
            predictions["persistence_pred"],
            color=COLORS["persistence"],
            linewidth=1.6,
            linestyle="--",
            label="Persistence",
            zorder=2,
        )

    ax.set_title("Actual vs predicted inflation, 2024–2025 test period")
    ax.set_xlabel("Test month")
    ax.set_ylabel("Headline inflation, y/y (percentage points)")
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
    ax.margins(x=0.02)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.24), ncol=4, frameon=False)
    ax.grid(True)
    fig.tight_layout()
    return fig


def comparison_table(comparison: pd.DataFrame) -> pd.DataFrame:
    frame = comparison.set_index("model").loc[MODEL_ORDER].reset_index()
    frame["model"] = frame["model"].map(DISPLAY_NAMES)
    columns = [
        "model",
        "r2_train",
        "mae_train",
        "r2_test",
        "mae_test",
        "rmse_test",
        "cv_mae_mean",
        "cv_mae_std",
    ]
    return frame[columns].rename(
        columns={
            "model": "Model",
            "r2_train": "Train R²",
            "mae_train": "Train MAE",
            "r2_test": "Test R²",
            "mae_test": "Test MAE",
            "rmse_test": "Test RMSE",
            "cv_mae_mean": "CV MAE mean",
            "cv_mae_std": "CV MAE std",
        }
    )


def prediction_table(predictions: pd.DataFrame) -> pd.DataFrame:
    frame = predictions.copy()
    frame["lr_error"] = frame["actual"] - frame["linear_regression_pred"]
    frame["rf_error"] = frame["actual"] - frame["random_forest_pred"]
    frame["date"] = frame["date"].dt.strftime("%b %Y")
    return frame.rename(
        columns={
            "date": "Month",
            "actual": "Actual",
            "persistence_pred": "Persistence",
            "linear_regression_pred": "Linear Regression",
            "random_forest_pred": "Random Forest",
            "lr_error": "LR error",
            "rf_error": "RF error",
        }
    )


def render_table(frame: pd.DataFrame) -> None:
    st.markdown(TABLE_STYLE + format_table(frame), unsafe_allow_html=True)


def render_sidebar(cleaned: pd.DataFrame) -> tuple:
    st.sidebar.header("Controls")
    min_date = cleaned["date"].min().date()
    max_date = cleaned["date"].max().date()
    selected = st.sidebar.date_input(
        "Date range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
        help=(
            "Filters the macro trends tab and the exportable data table. "
            "The monthly data snaps the selection to whole months."
        ),
    )
    if isinstance(selected, (tuple, list)) and len(selected) == 2:
        start, end = selected
    else:
        start = end = selected

    start_ts = pd.Timestamp(start).to_period("M").start_time.normalize()
    end_ts = pd.Timestamp(end).to_period("M").end_time.normalize()
    if start_ts > end_ts:
        st.sidebar.error("Start date must be before end date.")
        st.stop()

    st.sidebar.divider()
    st.sidebar.caption(
        "Sample: 57 monthly rows (2021-04 to 2025-12). "
        "Test period: 2024-01 to 2025-12."
    )
    st.sidebar.caption(
        "This dashboard reads saved Phase 3 artefacts; it does not retrain models."
    )
    return start_ts, end_ts


def render_kpis(cleaned: pd.DataFrame, comparison: pd.DataFrame) -> None:
    latest = latest_values(cleaned)
    inflation_change = monthly_change(cleaned, cfg.TARGET)
    policy_change = monthly_change(cleaned, "policy_rate")
    fx_change = monthly_change(cleaned, "usd_ghs")
    best = comparison.sort_values("mae_test").iloc[0]

    col1, col2, col3, col4 = st.columns(4)
    col1.metric(
        "Latest inflation",
        f"{latest['inflation']:.1f}%",
        delta=f"{inflation_change:+.1f} pp m/m",
        delta_color="inverse",
        help=f"Latest selected month: {latest['date']:%b %Y}",
    )
    col2.metric(
        "Latest policy rate",
        f"{latest['policy_rate']:.1f}%",
        delta=f"{policy_change:+.1f} pp m/m",
    )
    col3.metric(
        "Latest USD/GHS",
        f"{latest['usd_ghs']:.2f}",
        delta=f"{fx_change:+.2f} GHS m/m",
        delta_color="inverse",
    )
    col4.metric(
        "Best test MAE",
        f"{best['mae_test']:.2f} pp",
        delta=DISPLAY_NAMES.get(best["model"], best["model"]),
        delta_color="off",
        help="Lowest test MAE among persistence, Linear Regression, and Random Forest.",
    )


def render_macro_tab(cleaned: pd.DataFrame, start, end) -> None:
    frame = filter_period(cleaned, start, end)
    if frame.empty:
        st.warning("No observations in the selected date range.")
        return

    st.subheader("Macro trends in the selected range")
    st.caption(
        "Inflation and the policy rate use the left axis; USD/GHS uses the right axis. "
        "The shaded region marks the 2024–2025 test period when it overlaps the selection."
    )
    fig = macro_figure(frame, test_start=cfg.TEST_START)
    st.pyplot(fig, clear_figure=True)

    latest = latest_values(frame)
    col1, col2, col3 = st.columns(3)
    col1.metric("Selected-range inflation", f"{latest['inflation']:.1f}%")
    col2.metric("Selected-range policy rate", f"{latest['policy_rate']:.1f}%")
    col3.metric("Selected-range USD/GHS", f"{latest['usd_ghs']:.2f}")

    table = frame[["date", cfg.TARGET, "policy_rate", "usd_ghs"]].copy()
    table["date"] = table["date"].dt.strftime("%b %Y")
    table = table.rename(
        columns={
            "date": "Month",
            cfg.TARGET: "Inflation (%)",
            "policy_rate": "Policy rate (%)",
            "usd_ghs": "USD/GHS (GHS per USD)",
        }
    )
    with st.expander("View selected data", expanded=False):
        render_table(table)
        st.download_button(
            "Download selected data (CSV)",
            data=frame.to_csv(index=False),
            file_name="selected_macro_data.csv",
            mime="text/csv",
        )


def render_model_tab(comparison: pd.DataFrame) -> None:
    st.subheader("Model comparison")
    st.caption(
        "Lower MAE/RMSE is better. A difference is treated as material in the report "
        "when it is at least 1.0 pp of MAE or 20% relative MAE."
    )
    fig = comparison_figure(comparison)
    st.pyplot(fig, clear_figure=True)
    render_table(comparison_table(comparison))

    persistence = comparison.set_index("model").loc["persistence"]
    lr = comparison.set_index("model").loc["linear_regression"]
    rf = comparison.set_index("model").loc["random_forest_default"]
    st.info(
        "Linear Regression beats the default Random Forest by "
        f"{rf['mae_test'] - lr['mae_test']:.2f} pp of test MAE. "
        "Persistence beats both: "
        f"{lr['mae_test'] - persistence['mae_test']:.2f} pp better than Linear Regression "
        f"and {rf['mae_test'] - persistence['mae_test']:.2f} pp better than Random Forest. "
        "The RF failure is an extrapolation failure, not evidence of a superior non-linear channel."
    )


def render_importance_tab(importance: pd.DataFrame) -> None:
    st.subheader("What drives the Random Forest?")
    st.caption(
        "Impurity importance is measured on training data; permutation importance is measured "
        "on the 24-month test set with 30 repeats. Large train values and small test values "
        "are consistent with overfitting."
    )
    fig = importance_figure(importance)
    st.pyplot(fig, clear_figure=True)

    table = importance.copy()
    table = table.rename(
        columns={
            "feature": "Feature",
            "importance_impurity": "Impurity importance",
            "permutation_mae_train_mean": "Permutation MAE increase (train)",
            "permutation_mae_train_std": "Permutation std (train)",
            "permutation_mae_test_mean": "Permutation MAE increase (test)",
            "permutation_mae_test_std": "Permutation std (test)",
        }
    )
    render_table(table)
    st.caption(
        "Interpretation: inflation persistence dominates both panels. The FX and policy-rate "
        "features contribute little on held-out data, and their test effects are noisy."
    )


def render_prediction_tab(
    predictions: pd.DataFrame, comparison: pd.DataFrame
) -> None:
    st.subheader("Actual vs predicted, 2024–2025")
    show_persistence = st.checkbox("Include persistence benchmark", value=True)
    fig = prediction_figure(predictions, show_persistence=show_persistence)
    st.pyplot(fig, clear_figure=True)

    metrics = comparison.set_index("model")
    lr_mae = metrics.loc["linear_regression", "mae_test"]
    rf_mae = metrics.loc["random_forest_default", "mae_test"]
    st.caption(
        f"Test MAE: Linear Regression {lr_mae:.2f} pp; Random Forest {rf_mae:.2f} pp. "
        "The Random Forest stays near the training-period inflation level while actual "
        "inflation falls to 5.4% in December 2025."
    )

    table = prediction_table(predictions)
    with st.expander("View test predictions and errors", expanded=False):
        render_table(table)
        st.download_button(
            "Download test predictions (CSV)",
            data=predictions.to_csv(index=False),
            file_name="test_predictions.csv",
            mime="text/csv",
        )


def render_notes_tab(cleaned: pd.DataFrame) -> None:
    st.subheader("Method, data, and caveats")
    st.markdown(
        """
**Pipeline.** Raw StatsGH/BoG data → monthly alignment and lag features →
chronological train/test split → Linear Regression and Random Forest →
saved metrics, predictions, coefficients, and importances → this dashboard.

- **Train:** January 2021 to December 2023 (33 monthly rows).
- **Test:** January 2024 to December 2025 (24 monthly rows).
- **Features:** `policy_rate_lag1`, `usd_ghs_lag1`, `usd_ghs_lag3`, `inflation_lag1`.
- **Target:** headline CPI inflation, year on year.
- **Benchmark:** persistence (last month’s inflation).

**Verdict.** The evidence does not support a material non-linear advantage in this sample.
The linear model is the better of the two specified models, but persistence is the strongest
forecast. The 2025 disinflation is a structural break relative to the training period, so the
exercise is a predictive comparison, not a causal test.

**Data caveats.** The StatsGH monthly CPI endpoint was empty, so the IMF-vintage CPI tracker
series is used. The BoG historical interbank FX table is the FX source. Monthly FX is the
arithmetic mean of business-day mid rates; the policy rate uses the last known month-end value.
See `reports/phase1_data_inspection.md`, `reports/phase2_cleaning_report.md`, and
`reports/phase4_evaluation_report.md` for details.
"""
    )

    st.download_button(
        "Download cleaned data (CSV)",
        data=cleaned.to_csv(index=False),
        file_name="cleaned_data.csv",
        mime="text/csv",
    )

    st.caption(
        "How to run: `.venv/bin/streamlit run src/dashboard.py` from the project root. "
        "This is a local demonstration dashboard; there is no authentication, database, or deployment."
    )


def main() -> None:
    configure_style()
    st.set_page_config(
        page_title="Ghana Macro-Financial Transmission Dashboard",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    try:
        data = load_data()
    except Exception as exc:
        st.error(f"Could not load dashboard inputs: {exc}")
        st.stop()

    cleaned = data["cleaned"]
    predictions = data["predictions"]
    comparison = data["comparison"]
    importance = data["importance"]

    st.title("Ghana Macro-Financial Transmission Dashboard")
    st.caption(
        "Policy rate, USD/GHS, and inflation, 2021–2025 · "
        "Linear Regression vs Random Forest · saved Phase 3 artefacts"
    )
    st.markdown(
        "**Research question:** can simple, interpretable models capture inflation’s "
        "relationship with the policy rate and the exchange rate during Ghana’s 2025 "
        "disinflation, and does the relationship look linear or non-linear?"
    )

    start, end = render_sidebar(cleaned)
    render_kpis(filter_period(cleaned, start, end), comparison)
    st.divider()

    tab_macro, tab_models, tab_importance, tab_predictions, tab_notes = st.tabs(
        [
            "Macro trends",
            "Model comparison",
            "Feature importance",
            "Test predictions",
            "Data & notes",
        ]
    )
    with tab_macro:
        render_macro_tab(cleaned, start, end)
    with tab_models:
        render_model_tab(comparison)
    with tab_importance:
        render_importance_tab(importance)
    with tab_predictions:
        render_prediction_tab(predictions, comparison)
    with tab_notes:
        render_notes_tab(cleaned)

    st.divider()
    st.caption(
        "Sources: StatsGH Data API / CPI tracker (CC BY 4.0; original GSS/IMF data) and "
        "Bank of Ghana historical interbank FX rates. "
        "This dashboard is a local course-project demonstration."
    )


if __name__ == "__main__":
    main()
