import sys
from datetime import date
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import dashboard as db


def test_load_data_returns_all_dashboard_inputs() -> None:
    data = db.load_data()
    assert data["cleaned"].shape == (57, 8)
    assert data["predictions"].shape[0] == 24
    assert set(db.MODEL_ORDER).issubset(set(data["comparison"]["model"]))
    assert len(data["importance"]) == 4
    assert not data["predictions"].isna().any().any()


def test_filter_period_respects_bounds() -> None:
    cleaned = db.load_data()["cleaned"]
    frame = db.filter_period(cleaned, "2022-01-01", "2022-12-01")
    assert frame["date"].min() == pd.Timestamp("2022-01-01")
    assert frame["date"].max() == pd.Timestamp("2022-12-01")
    assert len(frame) == 12

    with pytest.raises(ValueError):
        db.filter_period(cleaned, "2023-01-01", "2022-01-01")


def test_latest_values_and_monthly_change() -> None:
    cleaned = db.load_data()["cleaned"]
    latest = db.latest_values(cleaned)
    assert latest["date"] == pd.Timestamp("2025-12-01")
    assert latest["inflation"] == pytest.approx(5.4)
    assert latest["policy_rate"] == pytest.approx(18.0)
    assert latest["usd_ghs"] == pytest.approx(11.27835)
    assert db.monthly_change(cleaned, "inflation_yoy") < 0


def test_figures_build_and_close() -> None:
    data = db.load_data()
    frame = db.filter_period(data["cleaned"], "2021-04-01", "2025-12-01")

    figures = [
        db.macro_figure(frame, db.cfg.TEST_START),
        db.comparison_figure(data["comparison"]),
        db.importance_figure(data["importance"]),
        db.prediction_figure(data["predictions"], show_persistence=True),
    ]
    for figure in figures:
        assert figure.axes
    plt.close("all")


def test_dashboard_renders_without_exception() -> None:
    app = AppTest.from_file(
        str(Path(__file__).resolve().parents[1] / "src" / "dashboard.py"),
        default_timeout=60,
    ).run()

    assert not app.exception
    assert not app.error
    assert app.title[0].value == "Ghana Macro-Financial Transmission Dashboard"
    assert len(app.tabs) == 5
    assert [metric.label for metric in app.metric[:4]] == [
        "Latest inflation",
        "Latest policy rate",
        "Latest USD/GHS",
        "Best test MAE",
    ]


def test_dashboard_date_filter_updates_kpis() -> None:
    app = AppTest.from_file(
        str(Path(__file__).resolve().parents[1] / "src" / "dashboard.py"),
        default_timeout=60,
    ).run()
    app.date_input[0].set_value((date(2022, 1, 1), date(2022, 12, 1))).run()

    assert not app.exception
    assert app.metric[0].label == "Latest inflation"
    assert app.metric[0].value == "52.1%"
    assert app.metric[1].value == "27.0%"
    assert app.metric[2].value == "10.03"
