import sys
from pathlib import Path

import pandas as pd
import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import config as cfg
import evaluate

EXPECTED_FIGURES = {
    "fig1_actual_vs_predicted.png",
    "fig2_rf_feature_importance.png",
    "fig3_correlation_heatmap.png",
    "fig4_lr_residuals.png",
    "fig5_context_trends.png",
    "fig6_lagged_scatter.png",
    "fig7_test_error.png",
}


@pytest.fixture(scope="module")
def generated() -> dict:
    evaluate.main()
    return evaluate.load_artefacts()


def test_artefacts_cover_the_test_period(generated: dict) -> None:
    predictions = generated["predictions"]
    assert len(predictions) == 24
    assert predictions["date"].min() == pd.Timestamp(cfg.TEST_START)
    assert predictions["date"].max() == pd.Timestamp("2025-12-01")
    assert not predictions["date"].duplicated().any()
    assert not predictions.isna().any().any()


def test_cleaned_data_contains_modelling_columns(generated: dict) -> None:
    cleaned = generated["cleaned"]
    for column in [cfg.TARGET, *cfg.FEATURES]:
        assert column in cleaned.columns


def test_figure_manifest_lists_every_figure(generated: dict) -> None:
    manifest = pd.read_csv(cfg.REPORTS / "phase4_figure_manifest.csv")
    assert len(manifest) == len(EXPECTED_FIGURES)
    assert set(manifest["filename"]) == EXPECTED_FIGURES


def test_figures_are_saved_at_report_quality(generated: dict) -> None:
    for filename in sorted(EXPECTED_FIGURES):
        path = cfg.FIGURES / filename
        assert path.exists(), filename
        assert path.stat().st_size > 20_000, filename
        with Image.open(path) as image:
            dpi = image.info.get("dpi", (0, 0))
            assert dpi[0] >= 150, (filename, dpi)
            assert dpi[1] >= 150, (filename, dpi)
            assert image.width >= 1000, (filename, image.size)


def test_figure_one_uses_the_two_primary_models(generated: dict) -> None:
    comparison = generated["comparison"]
    assert {"linear_regression", "random_forest_default"}.issubset(
        set(comparison["model"])
    )
    assert "persistence" in set(comparison["model"])
