"""FastAPI application for REGIN forecasting workflows."""

from __future__ import annotations

import logging
import re
import time
import uuid
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from regin.analytics import summarize_generation
from regin.config import API_VERSION, MAX_UPLOAD_BYTES
from regin.data import DataValidationError, load_history_csv
from regin.forecasting import ForecastError, forecast_generation
from regin.observability import request_metrics
from regin.sample_data import generate_demo_history

STATIC_DIR = Path(__file__).resolve().parent / "static"
LOGGER = logging.getLogger("regin.api")
REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,64}$")

app = FastAPI(
    title="REGIN Renewable Generation Forecasting Intelligence Network",
    description=(
        "Hourly solar and wind generation forecasts with CSV validation, "
        "chronological model evaluation, and an analyst dashboard. Forecasts are advisory only."
    ),
    version=API_VERSION,
    docs_url="/docs",
    redoc_url=None,
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


def _route_template(request: Request) -> str:
    """Return a bounded route template instead of a potentially sensitive raw URL."""
    route = request.scope.get("route")
    return getattr(route, "path", "unmatched")


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """Add browser security headers, request IDs, and process-local request telemetry."""
    supplied_id = request.headers.get("x-request-id", "")
    request_id = supplied_id if REQUEST_ID_PATTERN.fullmatch(supplied_id) else uuid.uuid4().hex
    request.state.request_id = request_id
    started = time.perf_counter()

    try:
        response = await call_next(request)
    except Exception:
        duration_ms = (time.perf_counter() - started) * 1000.0
        request_metrics.record(_route_template(request), 500, duration_ms)
        LOGGER.exception(
            "request_failed",
            extra={
                "request_id": request_id,
                "method": request.method,
                "route": _route_template(request),
                "status_code": 500,
                "duration_ms": round(duration_ms, 3),
            },
        )
        raise

    duration_ms = (time.perf_counter() - started) * 1000.0
    route = _route_template(request)
    request_metrics.record(route, response.status_code, duration_ms)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if request.url.path == "/" or request.url.path.startswith("/static/"):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; base-uri 'self'; object-src 'none'; "
            "frame-ancestors 'none'; form-action 'self'; script-src 'self'; "
            "style-src 'self'; img-src 'self' data:; connect-src 'self'"
        )
    LOGGER.info(
        "request_complete",
        extra={
            "request_id": request_id,
            "method": request.method,
            "route": route,
            "status_code": response.status_code,
            "duration_ms": round(duration_ms, 3),
        },
    )
    return response


async def _read_upload_history(file: UploadFile):
    """Read a bounded CSV upload, close it reliably, and normalize validation errors."""
    if not file.filename or Path(file.filename).suffix.lower() != ".csv":
        await file.close()
        raise HTTPException(status_code=415, detail="Upload a .csv file.")
    try:
        payload = await file.read(MAX_UPLOAD_BYTES + 1)
    finally:
        await file.close()
    if len(payload) > MAX_UPLOAD_BYTES:
        limit_mb = MAX_UPLOAD_BYTES // (1024 * 1024)
        raise HTTPException(status_code=413, detail=f"Upload exceeds the {limit_mb} MiB size limit.")
    try:
        return load_history_csv(payload)
    except DataValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/", include_in_schema=False)
async def dashboard() -> FileResponse:
    """Serve the static analyst dashboard."""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/v1/health")
async def health() -> dict[str, str]:
    """Return process health and API version."""
    return {"status": "ok", "service": "REGIN", "version": API_VERSION}


@app.get("/api/v1/ops/metrics")
async def operational_metrics() -> dict:
    """Return aggregate process-local request counts and bounded latency statistics."""
    return request_metrics.snapshot()


@app.post("/api/v1/analytics")
async def uploaded_analytics(file: UploadFile = File(...)) -> dict:
    """Return historical energy, generation-profile, data-quality, and ramp analytics."""
    history = await _read_upload_history(file)
    return await run_in_threadpool(summarize_generation, history)


@app.get("/api/v1/demo")
def demo_forecast(
    asset: Literal["solar", "wind"] = "solar",
    horizon: int = Query(default=24, ge=1, le=168),
) -> dict:
    """Forecast deterministic synthetic solar or wind history."""
    history = generate_demo_history(asset=asset, days=90)
    try:
        return forecast_generation(history, horizon=horizon, asset=asset)
    except (DataValidationError, ForecastError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/v1/forecast")
async def uploaded_forecast(
    file: UploadFile = File(...),
    horizon: int = Query(default=24, ge=1, le=168),
) -> dict:
    """Validate a CSV upload and return an hourly generation forecast."""
    history = await _read_upload_history(file)
    try:
        return await run_in_threadpool(forecast_generation, history, horizon, "uploaded")
    except (DataValidationError, ForecastError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.exception_handler(HTTPException)
async def http_error_handler(request: Request, exc: HTTPException) -> JSONResponse:
    """Keep client-facing errors in FastAPI's normal structured detail shape."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
        headers=exc.headers,
    )
