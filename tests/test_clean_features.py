import math
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import config as cfg
from clean_features import build_cleaned_dataset, validate_cleaned


def test_cleaned_dataset_invariants() -> None:
    frame, rows_before_drop = build_cleaned_dataset()
    assert rows_before_drop == 60
    assert len(frame) == 57
    assert frame["date"].is_unique
    assert frame["date"].is_monotonic_increasing
    assert frame[[cfg.TARGET, "policy_rate", "usd_ghs"] + cfg.FEATURES].isna().sum().sum() == 0
    assert frame[cfg.TARGET].between(5, 54).all()
    assert frame["policy_rate"].between(0, 100).all()
    assert (frame["usd_ghs"] > 0).all()
    validate_cleaned(frame)


def test_no_month_gaps() -> None:
    frame, _ = build_cleaned_dataset()
    expected = pd.date_range(frame["date"].min(), frame["date"].max(), freq="MS")
    assert list(frame["date"]) == list(expected)


def test_lag_correctness() -> None:
    frame, _ = build_cleaned_dataset()
    ordered = frame.sort_values("date").reset_index(drop=True)
    for index in range(1, len(ordered)):
        assert math.isclose(
            ordered.loc[index, "inflation_lag1"],
            ordered.loc[index - 1, cfg.TARGET],
        )
        assert math.isclose(
            ordered.loc[index, "policy_rate_lag1"],
            ordered.loc[index - 1, "policy_rate"],
        )
        assert math.isclose(
            ordered.loc[index, "usd_ghs_lag1"],
            ordered.loc[index - 1, "usd_ghs"],
        )
    for index in range(3, len(ordered)):
        assert math.isclose(
            ordered.loc[index, "usd_ghs_lag3"],
            ordered.loc[index - 3, "usd_ghs"],
        )


def test_features_exclude_current_month_values() -> None:
    assert "policy_rate" not in cfg.FEATURES
    assert "usd_ghs" not in cfg.FEATURES
    assert "policy_rate_lag1" in cfg.FEATURES
    assert "usd_ghs_lag1" in cfg.FEATURES
    assert "usd_ghs_lag3" in cfg.FEATURES
    assert "inflation_lag1" in cfg.FEATURES
