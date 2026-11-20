from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = ROOT / "data" / "raw"
DATA_INTERIM = ROOT / "data" / "interim"
DATA_PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"
MODELS = ROOT / "models"

STATSGH_BASE = "https://www.statsgh.com/api/data/"
STATSGH_DATASETS = {
    "policy_rate": "policy-rate",
    "cpi_inflation_monthly": "cpi-inflation-monthly",
    "cpi_inflation_annual": "cpi-inflation-annual",
    "bog_fx_rates": "bog-fx-rates",
    "commodity_prices": "commodity-prices",
    "gold_price": "gold-price",
}
STATSGH_CPI_TRACKER = "https://www.statsgh.com/trackers/cpi"

BOG_HISTORICAL_FX_PAGE = (
    "https://www.bog.gov.gh/treasury-and-the-markets/historical-interbank-fx-rates/"
)
BOG_AJAX_URL = "https://www.bog.gov.gh/wp-admin/admin-ajax.php"
BOG_FX_TABLE_ID = 40
BOG_FX_PAIR = "USDGHS"

START_DATE = "2021-01-01"
END_DATE = "2025-12-31"
TRAIN_END = "2023-12-31"
TEST_START = "2024-01-01"

TARGET = "inflation_yoy"
CLEANED_COLUMNS = [
    "date",
    "inflation_yoy",
    "policy_rate",
    "usd_ghs",
    "inflation_lag1",
    "policy_rate_lag1",
    "usd_ghs_lag1",
    "usd_ghs_lag3",
]
FEATURES = [
    "policy_rate_lag1",
    "usd_ghs_lag1",
    "usd_ghs_lag3",
    "inflation_lag1",
]

SEED = 42
RF_N_ESTIMATORS = 100
RF_N_JOBS = 1
CV_N_JOBS = -1
CV_SPLITS = 3
CV_TEST_SIZE = 6
PERMUTATION_REPEATS = 30
RF_SHALLOW_MAX_DEPTH = 3
RF_SHALLOW_MIN_SAMPLES_LEAF = 2
RF_PARAM_GRID = {
    "n_estimators": [100, 300],
    "max_depth": [2, 3, 4, None],
    "min_samples_leaf": [1, 2, 3],
    "max_features": [1.0, 0.75],
}
REQUEST_TIMEOUT = 30
BOG_TIMEOUT = 120
REQUEST_PAUSE_SECONDS = 1.0
USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)
