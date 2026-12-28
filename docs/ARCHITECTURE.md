# REGIN Architecture

## System context

REGIN is a single-service application. The browser communicates with a same-origin FastAPI API. The API validates input, calls the analytics or forecasting package, and returns JSON. Uploaded datasets are processed in memory and are not persisted.

```text
Browser dashboard
  | GET /api/v1/demo | POST /api/v1/forecast | POST /api/v1/analytics
  v
FastAPI application (regin/api.py)
  |-- upload byte limits and structured errors
  |-- request IDs, security headers, request logging
  |-- process-local metrics endpoint
  v
Data boundary (regin/data.py)
  |-- CSV parsing and schema checks
  |-- UTC timestamps, uniqueness, hourly cadence
  |-- finite, non-negative target values
  v
Analytics service (regin/analytics.py)
  |-- estimated interval energy and generation statistics
  |-- UTC hourly profiles and recent daily energy
  |-- zero-output and ramp-rate diagnostics
  |
Forecast engine (regin/features.py, regin/forecasting.py)
  |-- lag and rolling features
  |-- chronological holdout evaluation
  |-- seasonal-naive comparator, bias and skill score
  |-- seeded Random Forest, recursive forecasts
  |-- empirical holdout interval-coverage diagnostics
  v
JSON response --> accessible static dashboard
```

## Modules

- `regin/config.py`: validated environment-backed upload and dataset bounds.
- `regin/data.py`: parses uploaded CSV bytes and normalizes a regular hourly history.
- `regin/features.py`: constructs lagged, rolling, and cyclical calendar features.
- `regin/analytics.py`: summarizes validated hourly generation history without persisting source records.
- `regin/observability.py`: maintains thread-safe process-local request counters and a bounded latency sample.
- `regin/forecasting.py`: performs chronological evaluation, computes metrics and benchmark skill, fits the final model, and creates forecasts and empirical ranges.
- `regin/sample_data.py`: creates deterministic, explicitly synthetic solar and wind data for demos and tests.
- `regin/api.py`: exposes FastAPI endpoints, request tracing/metrics, and serves the static dashboard.
- `regin/static/`: framework-free HTML, CSS, and JavaScript. No external CDN or third-party script is loaded in the browser.

## Data contract and validation

The minimum input schema is `timestamp,generation_mw`. Timestamps are parsed as UTC and sorted. They must be unique and exactly one hour apart. Generation must be numeric, finite, non-negative, and complete. At least 504 observations are required to construct the 168-hour lag and a chronological holdout. Upload bytes and record count are bounded by configuration.

Irregular data is rejected rather than silently filled, interpolated, or aggregated. Such transformations can materially change ramp behavior and energy totals, so they belong in a documented upstream process.

## Historical analytics

The analytics service reports observation count, UTC coverage, generation distribution, zero-output share, mean generation by UTC hour, daily estimated energy for the most recent 30 days, and hourly ramp statistics. Estimated MWh is calculated by summing hourly MW observations under the assumption that each observation represents mean output during its one-hour interval. The assumption is included in the API response and must be checked against source telemetry semantics.

## Forecast method

Training rows use only values available before each target. Features include 1-, 24-, and 168-hour lags, 24- and 168-hour rolling means and standard deviations, and cyclical hour/day/year terms. The final chronological segment is used for evaluation. A seeded Random Forest is compared with a 24-hour seasonal-naive baseline, then refitted using all valid feature rows.

Metrics include MAE, RMSE, WAPE, prediction bias, and R² when defined. Model skill is expressed as percentage error reduction versus the baseline; negative values indicate worse performance. The interval radius is the empirical 90th percentile of absolute holdout residuals, and observed holdout coverage is returned for transparency. Neither metric guarantees future coverage.

For multi-step forecasts, each prediction is appended to history before constructing the next feature row. Error can accumulate over longer horizons.

## API contract

- `GET /api/v1/health`: process liveness and API version.
- `GET /api/v1/ops/metrics`: process-local aggregate request and latency metrics.
- `GET /api/v1/demo?asset=solar|wind&horizon=1..168`: deterministic synthetic demo forecast.
- `POST /api/v1/analytics`: multipart CSV historical analytics.
- `POST /api/v1/forecast?horizon=1..168`: multipart CSV upload and forecast.
- `GET /docs` and `GET /openapi.json`: API documentation and schema.

Every HTTP response includes an `X-Request-ID`. A valid bounded caller-supplied ID is propagated; otherwise the API generates one. Application request logs include the request ID, method, route template, status, and elapsed time. They omit raw query strings and request bodies.

Forecast responses contain `asset`, `history`, `forecast`, `metrics`, `baseline_metrics`, `model_skill`, `validation`, `model`, `model_metadata`, `data_profile`, and `generated_at`. Validation failures return 4xx responses with a `detail` field.

## Security and privacy

- Uploads are size- and row-bounded, parsed in memory, and not retained.
- Oversized CSV payloads are rejected with HTTP 413.
- Browser security headers disable MIME sniffing and framing and constrain browser permissions.
- Uploaded file values are inserted into the UI using text nodes, not HTML markup.
- Request telemetry contains route templates and aggregate status/latency values; it does not retain client IPs, raw URLs, request bodies, or uploaded records.
- No authentication is included because the target is a local analyst workspace. Do not expose an unauthenticated instance to an untrusted public network; put it behind an authenticated reverse proxy before wider deployment.
- No credentials or external API keys are required.

## Operations and limitations

The Docker image runs the application as a non-root user. Compose binds the host port to loopback and includes a health check. Request counters and latency samples are process-local, in-memory, and reset on restart. A multi-worker or multi-instance deployment needs a shared telemetry backend for fleet-level monitoring.

Production hosting should add HTTPS termination, identity/access management, request-rate controls, monitoring, and a retention policy if persistence is introduced. The model does not use weather forecasts, outages, curtailment, plant availability, capacity changes, market prices, or grid constraints. Demo data is synthetic. Forecasts are decision support only and must not be used as autonomous control signals.
