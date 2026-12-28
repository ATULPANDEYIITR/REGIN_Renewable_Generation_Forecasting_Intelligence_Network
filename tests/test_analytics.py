"""Tests for renewable generation history analytics."""

from __future__ import annotations

import numpy as np
import pandas as pd

from regin.analytics import summarize_generation


def test_summary_calculates_hourly_energy_and_coverage(hourly_history: pd.DataFrame) -> None:
    result = summarize_generation(hourly_history)
    expected_energy = float(hourly_history["generation_mw"].sum())

    assert result["observations"] == len(hourly_history)
    assert result["coverage_hours"] == len(hourly_history)
    assert result["energy"]["estimated_total_mwh"] == round(expected_energy, 4)
    assert len(result["mean_generation_by_utc_hour"]) == 24
    assert result["quality"]["missing_hours"] == 0
    assert len(result["daily_energy_last_30_days_mwh"]) == 30


def test_summary_reports_ramps_and_zero_output_share() -> None:
    periods = 21 * 24
    timestamps = pd.date_range("2026-01-01T00:00:00Z", periods=periods, freq="h")
    values = np.tile([0.0, 10.0, 20.0, 10.0], periods // 4)
    frame = pd.DataFrame({"timestamp": timestamps, "generation_mw": values})

    result = summarize_generation(frame)

    assert result["ramps"]["maximum_upward_mw_per_hour"] == 10.0
    assert result["ramps"]["maximum_downward_mw_per_hour"] == -10.0
    assert result["quality"]["zero_output_percent"] == 25.0
