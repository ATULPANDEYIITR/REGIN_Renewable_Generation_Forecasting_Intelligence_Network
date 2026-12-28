# REGIN — Renewable Generation Forecasting Intelligence Network

REGIN is a renewable-generation forecasting workspace for hourly solar and wind data. It combines validated CSV ingestion, deterministic synthetic histories, a reproducible machine-learning forecast, chronological holdout evaluation, empirical error ranges, historical generation analytics, an analyst dashboard, and a JSON API.

> **Operational boundary:** REGIN is a decision-support forecast tool. It is not a grid-protection, dispatch, bidding, or autonomous control system. Validate all outputs against operational procedures before use.

## Capabilities

- Recursive forecasts for 1–168 hourly steps.
- Reproducible synthetic solar and wind demonstration datasets.
- CSV validation for schema, timestamps, hourly cadence, finite values, and non-negative MW.
- Chronological holdout metrics (MAE, RMSE, WAPE, prediction bias, and R² when defined).
- Seasonal-naive 24-hour baseline comparison and model error-reduction scores.
- Empirical holdout interval coverage diagnostics and model configuration metadata.
- Historical generation analytics: estimated energy, mean/median/peak output, zero-output share, UTC hourly profiles, daily energy, and ramp-rate statistics.
- Responsive dashboard with SVG charts, performance indicators, generation profile, forecast table, asset/horizon selectors, and CSV upload.
- FastAPI health, demo, upload, analytics, and operational metrics endpoints.
- Request correlation IDs, request lifecycle logs, bounded process-local latency metrics, and structured API errors.
- pytest suite, Ruff lint configuration, dependency audit, container build validation, multi-version GitHub Actions, and Dependabot configuration.
- Non-root Docker image and loopback-bound Compose configuration.

## Quick start

Python 3.11 or newer is required.

```bash
python -m venv .venv
```

Activate the environment:

```powershell
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
```

```bash
# macOS / Linux
source .venv/bin/activate
```

Install and start:

```bash
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
python main.py
```

Open http://127.0.0.1:8000. The solar demo loads automatically. Select wind or change the horizon to explore the other configuration. API documentation is available at http://127.0.0.1:8000/docs.

## CSV contract

Upload a UTF-8 CSV with these required column names:

| Column | Type | Requirement |
| --- | --- | --- |
| `timestamp` | ISO-8601 date-time | Parseable, unique, and exactly hourly; normalized to UTC. |
| `generation_mw` | Number | Complete, finite, non-negative generation in MW. |

Example schema:

```csv
timestamp,generation_mw
2026-01-01T00:00:00Z,0.0
2026-01-01T01:00:00Z,0.0
2026-01-01T02:00:00Z,0.0
```

A valid history requires at least 21 consecutive days (504 hourly observations). Gaps, duplicate timestamps, non-hourly cadence, missing values, negative generation, and non-finite values are rejected. The default upload bound is 10 MiB and the default record bound is 100,000 rows. Oversized payloads receive HTTP 413. Uploads are processed in memory and are not persisted.

The historical energy estimate treats each hourly MW reading as the average output during its corresponding one-hour interval. Confirm this assumption against the source telemetry before using MWh totals operationally.

The first model uses only generation history and calendar cycles. It does not fabricate future weather, outage, curtailment, plant availability, or market signals.

## API

- `GET /api/v1/health` — process liveness and version.
- `GET /api/v1/ops/metrics` — process-local request totals, route/status counters, and latency percentiles.
- `GET /api/v1/demo?asset=solar&horizon=24` — synthetic solar forecast.
- `GET /api/v1/demo?asset=wind&horizon=168` — synthetic wind forecast.
- `POST /api/v1/forecast?horizon=24` — multipart CSV forecast.
- `POST /api/v1/analytics` — multipart CSV historical generation analytics.

Example forecast request:

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/forecast?horizon=24" \
  -F "file=@hourly_generation.csv"
```

Example analytics request:

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/analytics" \
  -F "file=@hourly_generation.csv"
```

Forecast responses include recent history, forecast points, model and baseline metrics, model skill, holdout interval coverage, model metadata, a historical data profile, and generation timestamp. Validation errors use 4xx status codes with a `detail` field. OpenAPI JSON is at `/openapi.json`.

Every HTTP response includes an `X-Request-ID` header. Operational metrics are volatile, process-local snapshots with a bounded 512-request latency window; they are not fleet-wide monitoring for multi-worker deployments.

## Model and evaluation

Training features include 1-, 24-, and 168-hour lags, 24- and 168-hour rolling means and standard deviations, and cyclical hour/day/year features. A seeded Random Forest is evaluated on the final chronological segment, compared with a 24-hour seasonal-naive model, then refitted on all valid rows. Recursive forecasts append each prediction before calculating the next step.

The displayed range is based on the 90th percentile of absolute holdout residuals. The response reports observed coverage on that same holdout. This is a descriptive empirical diagnostic, not a calibrated probabilistic guarantee. Forecast error can accumulate with longer recursive horizons. Model performance on synthetic demos is not evidence of performance on a real plant.

## Configuration

Copy `.env.example` to `.env`. The app reads:

| Variable | Default | Purpose |
| --- | --- | --- |
| `REGIN_HOST` | `127.0.0.1` | Bind host for `python main.py`; loopback by default. |
| `REGIN_PORT` | `8000` | Local server port. |
| `REGIN_MAX_UPLOAD_MB` | `10` | Maximum CSV upload size in MiB. |
| `REGIN_MAX_HISTORY_ROWS` | `100000` | Maximum number of hourly rows. |

Upload and row-limit settings must be positive integers. The host/port can also be passed directly to Uvicorn.

## Tests and quality

```bash
python -m pytest -q
ruff check .
```

GitHub Actions runs linting and tests on Python 3.11, 3.12, and 3.13 on feature-branch pushes and pull requests to `main`. Separate jobs audit runtime dependencies and build the Docker image. Dependabot checks Python and GitHub Actions dependencies weekly.

## Container

```bash
docker compose up --build
```

The dashboard is exposed on http://127.0.0.1:8000. The image runs as a non-root user and includes a health check. For network/public deployment, add HTTPS termination, authentication/authorization, request-rate controls, shared observability, and access restrictions. No paid service or external API credential is required by the repository.

## Architecture and operations

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/OPERATIONS.md](docs/OPERATIONS.md), [docs/ROADMAP.md](docs/ROADMAP.md), [PLAN.md](PLAN.md), [PROGRESS.md](PROGRESS.md), and [SECURITY.md](SECURITY.md). No cloud deployment is configured in this repository.

## License

No license is declared in this repository. This release does not add or change a license.
