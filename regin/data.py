"""CSV parsing and hourly generation-history validation."""

from __future__ import annotations

from io import BytesIO

import numpy as np
import pandas as pd
from pandas.errors import EmptyDataError, ParserError

from regin.config import MAX_HISTORY_ROWS, MAX_UPLOAD_BYTES, MIN_HISTORY_ROWS


class DataValidationError(ValueError):
    """Raised when an uploaded history violates the REGIN data contract."""


def normalize_history(frame: pd.DataFrame) -> pd.DataFrame:
    """Return a validated, chronologically ordered UTC hourly history."""
    if not isinstance(frame, pd.DataFrame):
        raise DataValidationError("Input must be a CSV table with timestamp and generation_mw columns.")
    if frame.empty:
        raise DataValidationError("The uploaded CSV contains no data rows.")
    missing = {"timestamp", "generation_mw"}.difference(frame.columns)
    if missing:
        missing_text = ", ".join(sorted(missing))
        raise DataValidationError(f"Missing required column(s): {missing_text}.")
    if len(frame) > MAX_HISTORY_ROWS:
        raise DataValidationError(f"History exceeds the {MAX_HISTORY_ROWS:,}-row limit.")

    timestamps = pd.to_datetime(frame["timestamp"], format="mixed", utc=True, errors="coerce")
    if timestamps.isna().any():
        raise DataValidationError("Every timestamp must be a valid ISO-8601 date-time.")

    generation = pd.to_numeric(frame["generation_mw"], errors="coerce")
    if generation.isna().any():
        raise DataValidationError("generation_mw must contain a numeric value for every row.")
    values = generation.to_numpy(dtype=float)
    if not np.isfinite(values).all():
        raise DataValidationError("generation_mw values must be finite numbers.")
    if (values < 0).any():
        raise DataValidationError("generation_mw must be non-negative.")

    normalized = pd.DataFrame({"timestamp": timestamps, "generation_mw": values})
    if normalized["timestamp"].duplicated().any():
        raise DataValidationError("Timestamps must be unique; aggregate duplicate records before upload.")
    normalized = normalized.sort_values("timestamp", kind="stable").reset_index(drop=True)
    intervals = normalized["timestamp"].diff().dropna()
    if not intervals.eq(pd.Timedelta(hours=1)).all():
        raise DataValidationError(
            "Hourly cadence is required: timestamps must be exactly one hour apart with no gaps."
        )
    if len(normalized) < MIN_HISTORY_ROWS:
        raise DataValidationError(
            f"At least {MIN_HISTORY_ROWS} hourly observations (21 days) are required."
        )
    return normalized


def load_history_csv(payload: bytes) -> pd.DataFrame:
    """Parse CSV bytes without persisting them and enforce input-size limits."""
    if not payload:
        raise DataValidationError("The uploaded file is empty.")
    if len(payload) > MAX_UPLOAD_BYTES:
        limit_mb = MAX_UPLOAD_BYTES // (1024 * 1024)
        raise DataValidationError(f"Upload exceeds the {limit_mb} MiB size limit.")
    try:
        frame = pd.read_csv(BytesIO(payload), nrows=MAX_HISTORY_ROWS + 1)
    except (EmptyDataError, ParserError, UnicodeDecodeError) as exc:
        raise DataValidationError("The file could not be parsed as a UTF-8 CSV.") from exc
    if len(frame) > MAX_HISTORY_ROWS:
        raise DataValidationError(f"History exceeds the {MAX_HISTORY_ROWS:,}-row limit.")
    return normalize_history(frame)
