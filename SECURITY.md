# Security Policy

## Supported versions

Security fixes are applied to the current default branch. Until a release process is established, users should deploy from a reviewed, tested commit rather than assuming every feature branch is production-ready.

## Reporting a vulnerability

Please do not publish exploit details in a public issue. Contact the repository owner through the private contact route available on the GitHub profile. Include the affected file or endpoint, impact, and a minimal reproduction. Do not include real plant telemetry, personal information, or credentials in a report.

## Application security boundaries

- CSV uploads are bounded by a configurable byte limit and row limit. Oversized CSV payloads are rejected with HTTP 413.
- Uploaded data is parsed in memory and is not persisted by REGIN.
- Dashboard content is rendered with text nodes for uploaded values; no external browser CDN is required.
- Responses include browser security headers and a request correlation ID.
- Application request logs and process-local metrics omit client IP addresses, raw query strings, request bodies, and uploaded records.
- The operational metrics endpoint exposes aggregate route/status counts and a bounded latency window. It does not provide fleet-wide monitoring or user-level activity history.

## Deployment guidance

REGIN is intended as a local analyst workspace by default. It does not implement user authentication or authorization. The Compose configuration binds to host loopback. Before exposing the service beyond a trusted workstation, use an authenticated HTTPS reverse proxy, enforce network restrictions and request limits, and protect the operational metrics endpoint.

Operational counters are process-local and volatile. Multi-worker or multi-instance deployments require a shared telemetry backend. Do not connect REGIN forecasts to autonomous dispatch, bidding, grid-protection, or plant-control systems.

See [docs/OPERATIONS.md](docs/OPERATIONS.md) for the deployment checklist and monitoring limitations.
