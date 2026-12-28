# REGIN Operations Guide

## Operating model

REGIN is a single-service FastAPI application. It is designed to run locally or behind a trusted, authenticated reverse proxy. The application does not include user authentication, a persistent database, a distributed task queue, or a shared telemetry backend.

Forecasts are decision-support outputs only. Do not connect the application directly to dispatch, protection, bidding, or autonomous plant-control systems.

## Start and validate

Install the project and development dependencies:

```bash
python -m pip install -e ".[dev]"
```

Run the service:

```bash
python main.py
```

The default bind address is `127.0.0.1:8000`. Open `http://127.0.0.1:8000` for the dashboard and `/docs` for the OpenAPI interface.

Run quality checks:

```bash
python -m pytest -q
ruff check .
```

Run with Docker Compose:

```bash
docker compose up --build
```

Compose publishes the service on host loopback only. The image runs as a non-root user and includes a health check.

## Operational endpoints

| Endpoint | Method | Purpose |
| --- | --- | --- |
| `/api/v1/health` | GET | Lightweight process liveness response and API version. |
| `/api/v1/ops/metrics` | GET | Aggregate process-local request and latency metrics. |
| `/api/v1/analytics` | POST | Validate an hourly CSV and return historical generation analytics. |
| `/api/v1/demo` | GET | Forecast deterministic synthetic solar or wind data. |
| `/api/v1/forecast` | POST | Forecast a validated uploaded hourly CSV. |

The health endpoint is a liveness check, not a test of external databases or third-party dependencies. REGIN currently has no external runtime dependency that requires a separate readiness probe.

## Request tracing and logging

Every HTTP response includes an `X-Request-ID` header. A caller-supplied ID is retained only when it matches the bounded pattern `[A-Za-z0-9._-]{1,64}`; otherwise REGIN generates a random identifier.

The API emits structured Python log records for completed and failed requests. The fields include request ID, HTTP method, route template, status code, and elapsed milliseconds. Raw query strings, upload content, and client IP addresses are not included in these application-level request log records.

Use the response request ID to correlate a client report with the application logs. Configure the process or container logging driver to forward logs to an approved centralized logging service where required.

## Metrics semantics and limits

`GET /api/v1/ops/metrics` returns:

- Total completed requests observed by this process.
- Request counts grouped by HTTP status code and FastAPI route template.
- p50, p95, and maximum latency over the most recent bounded sample window.

The latency window is capped at 512 samples by default. Metrics are volatile and reset when the process restarts. Counters and latency samples are local to one process. Multiple workers or replicas therefore expose different snapshots; do not sum or interpret one instance as a fleet-wide view.

The endpoint does not expose user identities, IP addresses, query parameters, request bodies, or uploaded records. Keep it on a trusted network or protect it with the same authenticated proxy policy as other operational endpoints when deploying beyond localhost.

## Upload handling

CSV uploads are read with a fixed byte limit and a configured row limit. Requests above the file-size limit receive HTTP 413. Invalid schemas, gaps, duplicate timestamps, incomplete values, negative generation, and histories shorter than 504 hourly observations receive HTTP 422. Files are parsed in memory and are not persisted.

The data profile treats each hourly MW reading as the average output for its corresponding one-hour interval when estimating MWh. Confirm that this convention matches the source system before using the reported energy total for operational or commercial decisions.

## Configuration

| Variable | Default | Description |
| --- | --- | --- |
| `REGIN_HOST` | `127.0.0.1` | Bind address used by `python main.py`. |
| `REGIN_PORT` | `8000` | Local application port. |
| `REGIN_MAX_UPLOAD_MB` | `10` | Maximum accepted CSV payload size in MiB. |
| `REGIN_MAX_HISTORY_ROWS` | `100000` | Maximum hourly records accepted per dataset. |

Invalid or non-positive numeric limits stop startup with a configuration error.

## Production deployment checklist

Before making REGIN reachable beyond a trusted workstation:

1. Terminate HTTPS at a maintained reverse proxy or ingress.
2. Enforce authentication and authorization at that boundary; the application itself is not an identity provider.
3. Restrict network access to approved analyst systems and operational zones.
4. Apply request-rate and connection limits at the proxy.
5. Set explicit request-body, timeout, and worker limits.
6. Forward application logs and metrics to an approved shared observability platform.
7. Add alerting and retention policies that match the deployment's security requirements.
8. Validate telemetry provenance, units, time zones, and data-quality assumptions with the asset owner.
9. Keep forecast output isolated from autonomous plant-control and grid-protection paths.

For multi-worker or multi-instance hosting, replace the process-local metrics implementation with a shared telemetry backend before relying on aggregate service-level indicators. No cloud target, database, authentication provider, or external telemetry service is configured by this repository.

## Incident handling

For an unexpected API failure, retain the UTC timestamp, endpoint, HTTP status code, and response `X-Request-ID`. Review application logs for the matching ID. Do not attach real plant telemetry, credentials, personal information, or sensitive operational network details to public GitHub issues. Follow [SECURITY.md](../SECURITY.md) for vulnerability reporting.
