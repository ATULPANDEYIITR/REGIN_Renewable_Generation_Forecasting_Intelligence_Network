"""Leakage-conscious lag, rolling, and calendar feature construction."""

from __future__ import annotations

import numpy as np
import pandas as pd

FEATURE_COLUMNS = [
    "lag_1",
    "lag_24",
    "lag_168",
    "rolling_mean_24",
    "rolling_std_24",
    "rolling_mean_168",
    "rolling_std_168",
    "hour_sin",
    "hour_cos",
    "weekday_sin",
    "weekday_cos",
    "year_day_sin",
    "year_day_cos",
]


def calendar_features(timestamp: pd.Timestamp) -> dict[str, float]:
    """Represent recurring calendar cycles without discontinuous integer edges."""
    stamp = pd.Timestamp(timestamp)
    hour = stamp.hour + stamp.minute / 60.0
    weekday = stamp.dayofweek
    year_day = stamp.dayofyear - 1
    year_length = 366 if stamp.is_leap_year else 365
    return {
        "hour_sin": float(np.sin(2 * np.pi * hour / 24)),
        "hour_cos": float(np.cos(2 * np.pi * hour / 24)),
        "weekday_sin": float(np.sin(2 * np.pi * weekday / 7)),
        "weekday_cos": float(np.cos(2 * np.pi * weekday / 7)),
        "year_day_sin": float(np.sin(2 * np.pi * year_day / year_length)),
        "year_day_cos": float(np.cos(2 * np.pi * year_day / year_length)),
    }


def build_training_frame(history: pd.DataFrame) -> pd.DataFrame:
    """Build supervised rows using only observations available before each target."""
    values = history["generation_mw"].astype(float)
    timestamps = pd.to_datetime(history["timestamp"], utc=True)
    features = pd.DataFrame(index=history.index)
    features["lag_1"] = values.shift(1)
    features["lag_24"] = values.shift(24)
    features["lag_168"] = values.shift(168)
    previous = values.shift(1)
    for window in (24, 168):
        features[f"rolling_mean_{window}"] = previous.rolling(window=window).mean()
        features[f"rolling_std_{window}"] = previous.rolling(window=window).std(ddof=0)
    calendar = pd.DataFrame([calendar_features(stamp) for stamp in timestamps], index=history.index)
    features = pd.concat([features, calendar], axis=1)
    features["generation_mw"] = values
    return features.dropna().reset_index(drop=True)


def build_next_features(timestamp: pd.Timestamp, observations: list[float]) -> pd.DataFrame:
    """Build one recursive forecast row from already observed or forecast values."""
    if len(observations) < 168:
        raise ValueError("At least 168 observations are required to construct forecast features.")
    latest = np.asarray(observations, dtype=float)
    row: dict[str, float] = {
        "lag_1": float(latest[-1]),
        "lag_24": float(latest[-24]),
        "lag_168": float(latest[-168]),
    }
    for window in (24, 168):
        sample = latest[-window:]
        row[f"rolling_mean_{window}"] = float(np.mean(sample))
        row[f"rolling_std_{window}"] = float(np.std(sample))
    row.update(calendar_features(timestamp))
    return pd.DataFrame([row], columns=FEATURE_COLUMNS)
