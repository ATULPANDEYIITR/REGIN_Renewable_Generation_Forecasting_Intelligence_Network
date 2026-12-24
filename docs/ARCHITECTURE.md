# REGIN Architecture

## System context

REGIN is a single-service application. The browser communicates with a same-origin FastAPI API. The API validates input, calls the forecasting package, and returns JSON. Uploaded datasets are processed in memory and are not persisted.

```text
Browser dashboard
  |  GET /api/v1/demo  |  POST /api/v1/forecast
  v
FastAPI application (regin/api.py)
  |-- request bounds and structured errors
  |-- security response headers
  v
Data boundary (regin/data.py)
  |-- CSV parsing and schema checks
  |-- UTC timestamps, uniqueness, hourly cadence
  |-- finite, non-negative target values
  v
Forecast engine (regin/features.py, regin/forecasting.py)
  |-- lag and rolling features
  |-- chronological holdout evaluation
  |-- seasonal-naive comparator
  |-- seeded Random Forest and recursive forecast
  v
JSON response --> accessible static dashboard
```

## Modules

- `regin/config.py`: validated environment-backed upload and dataset bounds.
- `regin/data.py`: parses uploaded CSV bytes and normalizes a regular hourly history.
- `regin/features.py`: constructs lagged, rolling, and cyclical calendar features.
- `regin/forecasting.py`: performs chronological evaluation, computes metrics, fits the final model, and creates forecasts and empirical ranges.
- `regin/sample_data.py`: creates deterministic, explicitly synthetic solar and wind data for demos and tests.
- `regin/api.py`: exposes FastAPI endpoints and serves the static dashboard.
- `regin/static/`: framework-free HTML, CSS, and JavaScript. No external CDN or third-party script is loaded in the browser.

## Data contract and validation

The minimum input schema is `timestamp,generation_mw`. Timestamps are parsed as UTC and sorted. They must be unique and exactly one hour apart. Generation must be numeric, finite, non-negative, and complete. At least 504 observations are required to construct the 168-hour lag and a chronological holdout. Upload bytes and record count are bounded by configuration.

Irregular data is rejected rather than silently filled, interpolated, or aggregated. Such transformations can materially change ramp behavior and energy totals, so they belong in a documented upstream process.

## Forecast method

Training rows use only values available before each target. Features include 1-, 24-, and 168-hour lags, 24- and 168-hour rolling means and standard deviations, and cyclical hour/day/year terms. The final chronological segment is used for evaluation. A seeded Random Forest is compared with a 24-hour seasonal-naive baseline, then refitted using all valid feature rows.

For multi-step forecasts, each prediction is appended to history before constructing the next feature row. Error can accumulate over longer horizons. The range is the empirical 90th percentile of absolute chronological holdout residuals, not a formal coverage guarantee.

## API contract

- `GET /api/v1/health`: process health and API version.
- `GET /api/v1/demo?asset=solar|wind&horizon=1..168`: deterministic synthetic demo forecast.
- `POST /api/v1/forecast?horizon=1..168`: multipart CSV upload and forecast.
- `GET /docs` and `GET /openapi.json`: API documentation and schema.

Responses contain `asset`, `history`, `forecast`, `metrics`, `baseline_metrics`, `validation`, `model`, and `generated_at`. Validation failures return 4xx responses with a `detail` field.

## Security and privacy

- Uploads are size- and row-bounded, parsed in memory, and not retained.
- Uploaded file values are inserted into the UI using text nodes, not HTML markup.
- Browser security headers disable MIME sniffing and framing and constrain browser permissions.
- No authentication is included because the target is a local analyst workspace. Do not expose an unauthenticated instance to an untrusted public network; put it behind an authenticated reverse proxy before wider deployment.
- No credentials or external API keys are required.

## Operations and limitations

The Docker image runs the application as a non-root user. Compose binds the host port to loopback and includes a health check. Production hosting should add HTTPS termination, identity/access management, request-rate controls, monitoring, and a retention policy if persistence is introduced.

The model does not use weather forecasts, outages, curtailment, plant availability, capacity changes, market prices, or grid constraints. Demo data is synthetic. Forecasts are decision support only and must not be used as autonomous control signals.
