"""Shared deterministic test fixtures."""

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def hourly_history() -> pd.DataFrame:
    """Return 30 days of regular non-negative sample generation."""
    periods = 30 * 24
    timestamps = pd.date_range("2026-01-01T00:00:00Z", periods=periods, freq="h")
    hour = timestamps.hour.to_numpy()
    daily = np.clip(np.sin(np.pi * (hour - 6) / 12), 0, None)
    noise = np.random.default_rng(11).normal(0, 0.5, periods)
    return pd.DataFrame(
        {"timestamp": timestamps, "generation_mw": np.maximum(0, 80 * daily + noise)}
    )
