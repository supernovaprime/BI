import pandas as pd

import config as cfg

MONTHLY_INDEX = pd.date_range(cfg.START_DATE, cfg.END_DATE, freq="MS")


def load_policy_rate() -> pd.DataFrame:
    frame = pd.read_csv(cfg.DATA_RAW / "policy_rate.csv")
    frame["effective_date"] = pd.to_datetime(frame["effective_date"], errors="coerce")
    frame["policy_rate"] = pd.to_numeric(frame["rate"], errors="coerce")
    frame = frame.dropna(subset=["effective_date", "policy_rate"])
    frame = frame[frame["effective_date"] <= pd.Timestamp(cfg.END_DATE)]
    frame = frame.sort_values("effective_date")
    frame = frame.drop_duplicates(subset=["effective_date"], keep="last")
    return frame[["effective_date", "policy_rate"]].reset_index(drop=True)


def load_usd_ghs() -> pd.DataFrame:
    frame = pd.read_csv(cfg.DATA_RAW / "usd_ghs_bog.csv")
    frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
    frame["mid"] = pd.to_numeric(frame["mid"], errors="coerce")
    frame = frame[frame["pair"] == cfg.BOG_FX_PAIR]
    frame = frame[
        (frame["date"] >= pd.Timestamp(cfg.START_DATE))
        & (frame["date"] <= pd.Timestamp(cfg.END_DATE))
    ]
    frame = frame.dropna(subset=["date", "mid"])
    frame["month"] = frame["date"].dt.to_period("M").dt.to_timestamp()
    monthly = (
        frame.groupby("month", as_index=False)["mid"]
        .mean()
        .rename(columns={"month": "date", "mid": "usd_ghs"})
    )
    return monthly


def load_inflation_monthly() -> pd.DataFrame:
    frame = pd.read_csv(cfg.DATA_RAW / "cpi_monthly_statsgh_tracker.csv")
    frame = frame[frame["series_key"] == "imf_cpi_m"]
    frame["period"] = pd.to_datetime(frame["period"], errors="coerce")
    frame["value"] = pd.to_numeric(frame["value"], errors="coerce")
    frame = frame[
        (frame["period"] >= pd.Timestamp(cfg.START_DATE))
        & (frame["period"] <= pd.Timestamp(cfg.END_DATE))
    ]
    frame = frame.dropna(subset=["period", "value"])
    frame["date"] = frame["period"].dt.to_period("M").dt.to_timestamp()
    monthly = (
        frame.groupby("date", as_index=False)["value"]
        .mean()
        .rename(columns={"value": "inflation_yoy"})
    )
    return monthly


def align_policy_rate(monthly_index: pd.DatetimeIndex, policy: pd.DataFrame) -> pd.DataFrame:
    monthly = pd.DataFrame({"date": monthly_index})
    monthly["month_end"] = monthly["date"] + pd.offsets.MonthEnd(0)
    monthly = monthly.sort_values("month_end")
    merged = pd.merge_asof(
        monthly,
        policy.sort_values("effective_date"),
        left_on="month_end",
        right_on="effective_date",
        direction="backward",
    )
    return merged[["date", "policy_rate"]]


def build_cleaned_dataset() -> tuple[pd.DataFrame, int]:
    frame = pd.DataFrame({"date": MONTHLY_INDEX})
    frame = frame.merge(load_inflation_monthly(), on="date", how="left")
    frame = frame.merge(load_usd_ghs(), on="date", how="left")
    frame = frame.merge(
        align_policy_rate(MONTHLY_INDEX, load_policy_rate()), on="date", how="left"
    )
    frame = frame.sort_values("date").reset_index(drop=True)

    frame["inflation_lag1"] = frame["inflation_yoy"].shift(1)
    frame["policy_rate_lag1"] = frame["policy_rate"].shift(1)
    frame["usd_ghs_lag1"] = frame["usd_ghs"].shift(1)
    frame["usd_ghs_lag3"] = frame["usd_ghs"].shift(3)

    required = [cfg.TARGET, "policy_rate", "usd_ghs"] + cfg.FEATURES
    row_count_before_drop = len(frame)
    frame = frame.dropna(subset=required).reset_index(drop=True)
    frame = frame[cfg.CLEANED_COLUMNS]
    return frame, row_count_before_drop


def outlier_summary(frame: pd.DataFrame) -> pd.DataFrame:
    records = []
    for column in [cfg.TARGET, "policy_rate", "usd_ghs"] + cfg.FEATURES:
        series = frame[column]
        mean = series.mean()
        std = series.std(ddof=0)
        z_scores = (series - mean) / std if std else series * 0
        records.append(
            {
                "column": column,
                "mean": mean,
                "std": std,
                "min": series.min(),
                "max": series.max(),
                "count_abs_z_gt_3": int((z_scores.abs() > 3).sum()),
            }
        )
    return pd.DataFrame(records)


def validate_cleaned(frame: pd.DataFrame) -> None:
    required = [cfg.TARGET, "policy_rate", "usd_ghs"] + cfg.FEATURES
    checks = []

    checks.append(("row_count_55_to_58", 55 <= len(frame) <= 58, len(frame)))
    checks.append(("start_year_2021", frame["date"].min().year == 2021, frame["date"].min()))
    checks.append(("end_year_2025", frame["date"].max().year == 2025, frame["date"].max()))
    checks.append(("no_missing_values", frame[required].isna().sum().sum() == 0, int(frame[required].isna().sum().sum())))
    checks.append(("unique_months", frame["date"].is_unique, int(frame["date"].duplicated().sum())))
    checks.append(("sorted_dates", frame["date"].is_monotonic_increasing, bool(frame["date"].is_monotonic_increasing)))

    expected_months = pd.date_range(frame["date"].min(), frame["date"].max(), freq="MS")
    checks.append(("no_month_gaps", len(expected_months) == len(frame), len(expected_months) - len(frame)))

    checks.append(("inflation_range_5_to_54", frame[cfg.TARGET].between(5, 54).all(), (frame[cfg.TARGET].min(), frame[cfg.TARGET].max())))
    checks.append(("policy_rate_range_0_to_100", frame["policy_rate"].between(0, 100).all(), (frame["policy_rate"].min(), frame["policy_rate"].max())))
    checks.append(("usd_ghs_positive", (frame["usd_ghs"] > 0).all(), (frame["usd_ghs"].min(), frame["usd_ghs"].max())))

    reference = {
        "2021-12-01": 12.6,
        "2023-12-01": 23.2,
        "2025-12-01": 5.4,
    }
    indexed = frame.set_index("date")
    for date_string, expected in reference.items():
        actual = float(indexed.loc[pd.Timestamp(date_string), cfg.TARGET])
        checks.append((f"reference_inflation_{date_string[:7]}", abs(actual - expected) < 0.05, actual))

    failures = [name for name, passed, detail in checks if not passed]
    for name, passed, detail in checks:
        print(f"[{'pass' if passed else 'fail'}] {name}: {detail}")
    if failures:
        raise AssertionError(f"Validation failed: {failures}")


def main() -> None:
    cfg.DATA_PROCESSED.mkdir(parents=True, exist_ok=True)

    frame, row_count_before_drop = build_cleaned_dataset()
    destination = cfg.DATA_PROCESSED / "cleaned_data.csv"
    frame.to_csv(destination, index=False)

    print(f"Rows before lag drop: {row_count_before_drop}")
    print(f"Rows dropped by lag/required-field filter: {row_count_before_drop - len(frame)}")
    print(f"Cleaned rows: {len(frame)}")
    print(f"Date range: {frame['date'].min().date()} to {frame['date'].max().date()}")
    print("Missing values per column:")
    print(frame.isna().sum().to_string())
    print("Sample rows:")
    print(frame.head(5).to_string(index=False))
    print("Tail rows:")
    print(frame.tail(5).to_string(index=False))

    validate_cleaned(frame)

    print("Outlier summary (retained by default):")
    print(outlier_summary(frame).to_string(index=False))
    print(f"Saved cleaned dataset to {destination}")


if __name__ == "__main__":
    main()
