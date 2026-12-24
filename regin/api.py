"""FastAPI application for REGIN forecasting workflows."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from regin.config import API_VERSION, MAX_UPLOAD_BYTES
from regin.data import DataValidationError, load_history_csv
from regin.forecasting import ForecastError, forecast_generation
from regin.sample_data import generate_demo_history

STATIC_DIR = Path(__file__).resolve().parent / "static"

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


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """Add browser security headers to dashboard and API responses."""
    response = await call_next(request)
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
    return response


@app.get("/", include_in_schema=False)
async def dashboard() -> FileResponse:
    """Serve the static analyst dashboard."""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/v1/health")
async def health() -> dict[str, str]:
    """Return process health and API version."""
    return {"status": "ok", "service": "REGIN", "version": API_VERSION}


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
    if not file.filename or Path(file.filename).suffix.lower() != ".csv":
        raise HTTPException(status_code=415, detail="Upload a .csv file.")
    payload = await file.read(MAX_UPLOAD_BYTES + 1)
    await file.close()
    try:
        history = load_history_csv(payload)
        return await run_in_threadpool(forecast_generation, history, horizon, "uploaded")
    except DataValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ForecastError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.exception_handler(HTTPException)
async def http_error_handler(request: Request, exc: HTTPException) -> JSONResponse:
    """Keep client-facing errors in FastAPI's normal structured detail shape."""
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail}, headers=exc.headers)
