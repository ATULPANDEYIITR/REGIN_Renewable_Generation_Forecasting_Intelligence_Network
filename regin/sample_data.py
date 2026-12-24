"""Deterministic synthetic solar and wind histories for demos and tests."""

from __future__ import annotations

import numpy as np
import pandas as pd


def generate_demo_history(asset: str = "solar", days: int = 90) -> pd.DataFrame:
    """Create a reproducible 100 MW solar or wind series; values are synthetic."""
    if asset not in {"solar", "wind"}:
        raise ValueError("asset must be 'solar' or 'wind'")
    if isinstance(days, bool) or not isinstance(days, int) or days < 21 or days > 365:
        raise ValueError("days must be an integer from 21 through 365")
    periods = days * 24
    timestamps = pd.date_range("2026-01-01T00:00:00Z", periods=periods, freq="h")
    rng = np.random.default_rng(2026 if asset == "solar" else 2027)
    hour = timestamps.hour.to_numpy(dtype=float)
    day = np.arange(periods, dtype=float) / 24.0
    if asset == "solar":
        daylight = np.clip(np.sin(np.pi * (hour - 6.0) / 12.0), 0.0, None)
        season = 0.86 + 0.12 * np.sin(2 * np.pi * day / 365.0)
        cloud = np.clip(0.91 + 0.07 * np.sin(2 * np.pi * day / 5.0), 0.68, 1.0)
        generation = 100.0 * daylight * season * cloud + rng.normal(0, 1.6, periods)
    else:
        synoptic = 0.55 + 0.13 * np.sin(2 * np.pi * day / 9.0)
        diurnal = 0.06 * np.sin(2 * np.pi * hour / 24.0 + 0.8)
        generation = 100.0 * (synoptic + diurnal) + rng.normal(0, 5.0, periods)
    return pd.DataFrame(
        {"timestamp": timestamps, "generation_mw": np.clip(generation, 0.0, 100.0)}
    )
