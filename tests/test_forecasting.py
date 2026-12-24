"""Tests for forecast horizon, metrics, and recursive output guarantees."""

import numpy as np
import pandas as pd
import pytest

from regin.forecasting import ForecastError, forecast_generation
from regin.sample_data import generate_demo_history


def test_forecast_returns_requested_horizon(hourly_history: pd.DataFrame) -> None:
    result = forecast_generation(hourly_history, horizon=24, asset="test")
    assert len(result["forecast"]) == 24
    assert result["asset"] == "test"
    assert result["validation"]["method"] == "chronological holdout"
    assert result["validation"]["samples"] > 0


def test_forecast_values_and_intervals_are_non_negative(hourly_history: pd.DataFrame) -> None:
    result = forecast_generation(hourly_history, horizon=12)
    for point in result["forecast"]:
        assert point["generation_mw"] >= 0
        assert point["lower_mw"] >= 0
        assert point["upper_mw"] >= point["generation_mw"]
        assert point["lower_mw"] <= point["generation_mw"]


def test_metrics_are_finite_or_explicitly_undefined(hourly_history: pd.DataFrame) -> None:
    result = forecast_generation(hourly_history, horizon=1)
    for metric_name in ("mae_mw", "rmse_mw", "wape_percent"):
        assert np.isfinite(result["metrics"][metric_name])
    assert result["metrics"]["r2"] is None or np.isfinite(result["metrics"]["r2"])


@pytest.mark.parametrize("horizon", [0, 169, -1])
def test_rejects_out_of_range_horizon(hourly_history: pd.DataFrame, horizon: int) -> None:
    with pytest.raises(ForecastError, match="1 through 168"):
        forecast_generation(hourly_history, horizon=horizon)


def test_demo_data_is_reproducible() -> None:
    first = generate_demo_history("wind", days=21)
    second = generate_demo_history("wind", days=21)
    pd.testing.assert_frame_equal(first, second)
