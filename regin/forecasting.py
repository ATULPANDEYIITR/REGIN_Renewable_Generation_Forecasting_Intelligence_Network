"""Chronological evaluation and recursive renewable-generation forecasting."""

from __future__ import annotations

from datetime import UTC, datetime

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

from regin.analytics import summarize_generation
from regin.config import MAX_FORECAST_HOURS
from regin.data import normalize_history
from regin.features import FEATURE_COLUMNS, build_next_features, build_training_frame


class ForecastError(ValueError):
    """Raised when a forecast request cannot be evaluated safely."""


def _model() -> RandomForestRegressor:
    return RandomForestRegressor(
        n_estimators=100,
        max_depth=14,
        min_samples_leaf=2,
        max_features=0.9,
        random_state=42,
        n_jobs=-1,
    )


def _metrics(actual: np.ndarray, predicted: np.ndarray) -> dict[str, float | None]:
    actual_values = np.asarray(actual, dtype=float)
    predicted_values = np.asarray(predicted, dtype=float)
    errors = actual_values - predicted_values
    absolute_error = np.abs(errors)
    denominator = float(np.sum(np.abs(actual_values)))
    variance = float(np.sum((actual_values - np.mean(actual_values)) ** 2))
    r_squared = None if variance <= 1e-12 else 1.0 - float(np.sum(errors**2)) / variance
    return {
        "mae_mw": round(float(np.mean(absolute_error)), 4),
        "rmse_mw": round(float(np.sqrt(np.mean(errors**2))), 4),
        "wape_percent": round(100 * float(np.sum(absolute_error)) / denominator, 4)
        if denominator > 1e-12
        else None,
        "bias_mw": round(float(np.mean(predicted_values - actual_values)), 4),
        "r2": round(r_squared, 4) if r_squared is not None else None,
    }


def _skill_percent(model_value: float, baseline_value: float) -> float | None:
    """Return percentage error reduction; negative values mean the model is worse."""
    if baseline_value <= 1e-12:
        return None
    return round(100.0 * (baseline_value - model_value) / baseline_value, 4)


def _iso(timestamp: pd.Timestamp) -> str:
    return pd.Timestamp(timestamp).isoformat().replace("+00:00", "Z")


def forecast_generation(frame: pd.DataFrame, horizon: int = 24, asset: str = "uploaded") -> dict:
    """Validate, evaluate, fit, and recursively forecast an hourly generation series."""
    if isinstance(horizon, bool) or not isinstance(horizon, int):
        raise ForecastError("Forecast horizon must be an integer from 1 through 168 hours.")
    if not 1 <= horizon <= MAX_FORECAST_HOURS:
        raise ForecastError("Forecast horizon must be from 1 through 168 hours.")
    history = normalize_history(frame)
    supervised = build_training_frame(history)
    if len(supervised) < 192:
        raise ForecastError("Not enough feature rows remain after lag construction for evaluation.")

    x = supervised[FEATURE_COLUMNS]
    y = supervised["generation_mw"].to_numpy(dtype=float)
    holdout_size = max(24, min(168, int(round(len(supervised) * 0.2))))
    split_index = len(supervised) - holdout_size
    if split_index < 168:
        raise ForecastError("History is too short to create a stable chronological holdout.")

    evaluation_model = _model()
    evaluation_model.fit(x.iloc[:split_index], y[:split_index])
    actual = y[split_index:]
    prediction = np.maximum(0.0, evaluation_model.predict(x.iloc[split_index:]))
    seasonal_naive = np.maximum(0.0, x["lag_24"].iloc[split_index:].to_numpy(dtype=float))
    model_metrics = _metrics(actual, prediction)
    baseline_metrics = _metrics(actual, seasonal_naive)
    absolute_residuals = np.abs(actual - prediction)
    interval_radius = float(np.quantile(absolute_residuals, 0.9))
    interval_coverage = float(np.mean(absolute_residuals <= interval_radius) * 100.0)

    final_model = _model()
    final_model.fit(x, y)
    observations = history["generation_mw"].astype(float).tolist()
    last_timestamp = pd.Timestamp(history["timestamp"].iloc[-1])
    forecast_points: list[dict[str, float | str]] = []
    for step in range(1, horizon + 1):
        forecast_timestamp = last_timestamp + pd.Timedelta(hours=step)
        next_x = build_next_features(forecast_timestamp, observations)
        value = max(0.0, float(final_model.predict(next_x)[0]))
        lower = max(0.0, value - interval_radius)
        upper = value + interval_radius
        forecast_points.append(
            {
                "timestamp": _iso(forecast_timestamp),
                "generation_mw": round(value, 4),
                "lower_mw": round(lower, 4),
                "upper_mw": round(upper, 4),
            }
        )
        observations.append(value)

    recent_history = history.tail(72)
    return {
        "asset": asset,
        "history": [
            {"timestamp": _iso(row.timestamp), "generation_mw": round(float(row.generation_mw), 4)}
            for row in recent_history.itertuples(index=False)
        ],
        "forecast": forecast_points,
        "metrics": model_metrics,
        "baseline_metrics": baseline_metrics,
        "model_skill": {
            "mae_improvement_percent": _skill_percent(
                model_metrics["mae_mw"], baseline_metrics["mae_mw"]
            ),
            "rmse_improvement_percent": _skill_percent(
                model_metrics["rmse_mw"], baseline_metrics["rmse_mw"]
            ),
            "interpretation": "Positive values indicate lower error than the seasonal-naive baseline.",
        },
        "validation": {
            "method": "chronological holdout",
            "samples": int(len(actual)),
            "holdout_hours": int(len(actual)),
            "interval": "90th percentile of absolute holdout residuals",
            "observed_interval_coverage_percent": round(interval_coverage, 4),
        },
        "model": "Random Forest (recursive, hourly)",
        "model_metadata": {
            "algorithm": "sklearn.ensemble.RandomForestRegressor",
            "n_estimators": 100,
            "max_depth": 14,
            "min_samples_leaf": 2,
            "random_state": 42,
            "feature_count": len(FEATURE_COLUMNS),
            "training_samples": int(len(y)),
        },
        "data_profile": summarize_generation(history),
        "generated_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
    }
