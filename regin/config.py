"""Runtime configuration with defensive environment parsing."""

from __future__ import annotations

import os

from dotenv import load_dotenv

load_dotenv()


def _positive_int(name: str, default: int) -> int:
    raw_value = os.getenv(name, str(default))
    try:
        value = int(raw_value)
    except ValueError as exc:
        raise RuntimeError(f"{name} must be a positive integer") from exc
    if value <= 0:
        raise RuntimeError(f"{name} must be a positive integer")
    return value


MAX_UPLOAD_BYTES = _positive_int("REGIN_MAX_UPLOAD_MB", 10) * 1024 * 1024
MAX_HISTORY_ROWS = _positive_int("REGIN_MAX_HISTORY_ROWS", 100_000)
MIN_HISTORY_ROWS = 24 * 21
MAX_FORECAST_HOURS = 24 * 7
API_VERSION = "1.0.0"
APP_HOST = os.getenv("REGIN_HOST", "127.0.0.1").strip() or "127.0.0.1"
APP_PORT = _positive_int("REGIN_PORT", 8000)
if APP_PORT > 65_535:
    raise RuntimeError("REGIN_PORT must be between 1 and 65535")
