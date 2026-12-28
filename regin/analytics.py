"""Historical generation analytics for renewable asset time series."""

from __future__ import annotations

import numpy as np
import pandas as pd

from regin.data import normalize_history


def _iso(timestamp: pd.Timestamp) -> str:
    """Format a timestamp as an unambiguous UTC ISO-8601 value."""
    return pd.Timestamp(timestamp).isoformat().replace("+00:00", "Z")


def summarize_generation(frame: pd.DataFrame) -> dict:
    """Summarize a validated hourly generation series without persisting source data.

    Hourly MW readings are treated as the mean output for their one-hour interval.
    Summing those readings therefore gives an estimated energy total in MWh.
    """
    history = normalize_history(frame)
    values = history["generation_mw"].to_numpy(dtype=float)
    timestamps = history["timestamp"]
    ramps = np.diff(values)
    absolute_ramps = np.abs(ramps)
    grouped_days = (
        history.assign(day=timestamps.dt.strftime("%Y-%m-%d"))
        .groupby("day", sort=True)["generation_mw"]
        .sum()
        .tail(30)
    )
    hourly_profile = history.assign(hour=timestamps.dt.hour).groupby("hour")[
        "generation_mw"
    ].mean()

    return {
        "observations": int(len(history)),
        "start_timestamp": _iso(timestamps.iloc[0]),
        "end_timestamp": _iso(timestamps.iloc[-1]),
        "coverage_hours": int((timestamps.iloc[-1] - timestamps.iloc[0]).total_seconds() // 3600) + 1,
        "generation": {
            "mean_mw": round(float(np.mean(values)), 4),
            "median_mw": round(float(np.median(values)), 4),
            "minimum_mw": round(float(np.min(values)), 4),
            "maximum_mw": round(float(np.max(values)), 4),
            "standard_deviation_mw": round(float(np.std(values)), 4),
        },
        "energy": {
            "estimated_total_mwh": round(float(np.sum(values)), 4),
            "average_daily_mwh": round(float(np.sum(values) / (len(values) / 24)), 4),
            "basis": "Hourly MW readings are treated as interval-average output; summed values estimate MWh.",
        },
        "quality": {
            "missing_hours": 0,
            "duplicate_timestamps": 0,
            "zero_output_percent": round(float(np.mean(values <= 1e-9) * 100), 4),
        },
        "ramps": {
            "mean_absolute_mw_per_hour": round(float(np.mean(absolute_ramps)), 4),
            "p95_absolute_mw_per_hour": round(float(np.quantile(absolute_ramps, 0.95)), 4),
            "maximum_upward_mw_per_hour": round(float(np.max(ramps)), 4),
            "maximum_downward_mw_per_hour": round(float(np.min(ramps)), 4),
        },
        "mean_generation_by_utc_hour": [
            {
                "hour": int(hour),
                "mean_mw": round(float(value), 4),
            }
            for hour, value in hourly_profile.items()
        ],
        "daily_energy_last_30_days_mwh": [
            {"date": str(day), "estimated_energy_mwh": round(float(value), 4)}
            for day, value in grouped_days.items()
        ],
    }
