"""Tests for CSV and time-series boundary validation."""

import pandas as pd
import pytest

from regin.data import DataValidationError, load_history_csv, normalize_history


def test_normalize_history_sorts_and_uses_utc(hourly_history: pd.DataFrame) -> None:
    shuffled = hourly_history.sample(frac=1, random_state=3)
    result = normalize_history(shuffled)
    assert result["timestamp"].is_monotonic_increasing
    assert str(result["timestamp"].dt.tz) == "UTC"
    assert len(result) == len(hourly_history)


def test_rejects_duplicate_timestamps(hourly_history: pd.DataFrame) -> None:
    duplicate = pd.concat([hourly_history, hourly_history.iloc[[0]]], ignore_index=True)
    with pytest.raises(DataValidationError, match="unique"):
        normalize_history(duplicate)


def test_rejects_hourly_gaps(hourly_history: pd.DataFrame) -> None:
    with pytest.raises(DataValidationError, match="Hourly cadence"):
        normalize_history(hourly_history.drop(index=12))


def test_rejects_negative_generation(hourly_history: pd.DataFrame) -> None:
    invalid = hourly_history.copy()
    invalid.loc[0, "generation_mw"] = -0.1
    with pytest.raises(DataValidationError, match="non-negative"):
        normalize_history(invalid)


def test_rejects_short_history(hourly_history: pd.DataFrame) -> None:
    with pytest.raises(DataValidationError, match="504"):
        normalize_history(hourly_history.head(200))


def test_rejects_invalid_timestamp(hourly_history: pd.DataFrame) -> None:
    invalid = hourly_history.copy()
    invalid["timestamp"] = invalid["timestamp"].astype(str)
    invalid.loc[0, "timestamp"] = "not-a-date"
    with pytest.raises(DataValidationError, match="ISO-8601"):
        normalize_history(invalid)


def test_load_csv_parses_expected_schema(hourly_history: pd.DataFrame) -> None:
    payload = hourly_history.to_csv(index=False).encode("utf-8")
    result = load_history_csv(payload)
    assert len(result) == len(hourly_history)


def test_rejects_missing_generation_column(hourly_history: pd.DataFrame) -> None:
    with pytest.raises(DataValidationError, match="Missing required column"):
        normalize_history(hourly_history.drop(columns=["generation_mw"]))


def test_rejects_non_finite_generation(hourly_history: pd.DataFrame) -> None:
    invalid = hourly_history.copy()
    invalid.loc[0, "generation_mw"] = float("inf")
    with pytest.raises(DataValidationError, match="finite"):
        normalize_history(invalid)


def test_rejects_missing_generation(hourly_history: pd.DataFrame) -> None:
    invalid = hourly_history.copy()
    invalid.loc[0, "generation_mw"] = float("nan")
    with pytest.raises(DataValidationError, match="numeric value"):
        normalize_history(invalid)
