# REGIN Delivery Plan

## Product objective

Deliver a maintainable, locally runnable renewable-generation forecasting service with an accessible dashboard, validated hourly CSV ingestion, reproducible solar/wind demonstrations, transparent time-ordered evaluation, historical analytics, operational visibility, and deployable packaging. The system is advisory only; it does not issue dispatch or control commands.

## Current delivery scope

- [x] Preserve the starting revision through the pre-existing `backup-before-agent` branch.
- [x] Implement strict hourly data validation and bounded in-memory CSV ingestion.
- [x] Implement lag/calendar features, seeded Random Forest forecasting, and chronological holdout evaluation.
- [x] Compare against a seasonal-naive baseline and describe empirical uncertainty ranges.
- [x] Expose FastAPI health, demo, and uploaded-history forecast endpoints.
- [x] Deliver a responsive, keyboard-accessible dashboard.
- [x] Add unit, validation, forecast, and API tests.
- [x] Add Python multi-version CI, Ruff linting, Docker packaging, and loopback-bound Compose configuration.
- [x] Add historical generation analytics and an analytics upload endpoint.
- [x] Add forecast bias, model skill, model metadata, and holdout interval-coverage diagnostics.
- [x] Add request IDs, request lifecycle logging, bounded process-local metrics, and an operational metrics endpoint.
- [x] Integrate historical profile and model-diagnostic views into the dashboard.
- [x] Add feature-branch CI, dependency auditing, container build verification, and Dependabot.
- [x] Document API, architecture, operational constraints, and the future development roadmap.
- [ ] Confirm all new GitHub Actions jobs for this branch complete successfully.
- [ ] Review the complete feature branch diff and open a pull request for review; do not merge without explicit authorization.

## Definition of done for the current engineering wave

- Existing endpoints and dashboard behavior remain compatible.
- New analytics and operational endpoints have focused automated tests.
- Oversized uploads fail with HTTP 413; malformed or irregular datasets fail with a structured 4xx response.
- Forecast evaluation outputs distinguish model error, benchmark skill, and observed empirical interval coverage.
- Operational metrics are bounded, process-local, and do not retain request bodies, raw URLs, or client IP addresses.
- CI executes linting/tests on supported Python versions, audits runtime dependencies, and builds the container.
- Documentation accurately states the MWh estimation assumption and monitoring limitations.

## Architecture decisions

- Hourly UTC series is the supported input cadence. Non-hourly data is rejected rather than silently resampled.
- The model uses generation history and calendar features only. Future exogenous data is not fabricated.
- A seeded Random Forest is the current baseline model; evaluation is compared with a 24-hour seasonal-naive baseline.
- Historical energy is estimated by summing hourly MW observations, assuming each is an interval-average value over one hour.
- Request metrics are process-local and volatile; fleet-level monitoring needs a shared backend.
- Uploaded datasets are not persisted.
- The application does not include user authentication or authorization. Do not expose it publicly without an authenticated access boundary.
- The repository does not declare a license; this work does not add or change one.

## Future milestones

See [docs/ROADMAP.md](docs/ROADMAP.md) for the prioritized data, forecasting, security, reliability, and scale roadmap. Asset registry, dataset lineage, rolling-origin evaluation, calibrated probabilistic forecasts, OIDC/RBAC, persistent storage, shared telemetry, and external data integrations require separate requirements and operational approval.
