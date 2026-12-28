# Changelog

All notable project changes are documented here.

## [1.1.0] - 2026-12-28

### Added

- Historical generation analytics for estimated energy, distribution, UTC hourly profiles, daily energy, zero-output share, and hourly ramps.
- Uploaded CSV analytics endpoint and a dashboard generation-profile view.
- Forecast prediction-bias metrics, baseline error-reduction scores, model metadata, and observed holdout interval coverage.
- Request correlation IDs, request lifecycle logs, aggregate operational metrics, and bounded latency tracking.
- HTTP 413 responses for CSV uploads above the configured file-size limit.
- CI for feature-branch pushes, runtime dependency auditing, Docker image build verification, and weekly Dependabot updates.
- Operations and engineering roadmap documentation.

### Notes

- Forecasts are advisory and must not be treated as autonomous operating commands.
- Historical MWh estimates assume each hourly MW reading represents the average output during its one-hour interval.
- Operational counters and latency windows are process-local and volatile.
- The repository's licensing status is unchanged.

## [1.0.0] - 2026-12-24

### Added

- Hourly renewable-generation data contract and bounded in-memory CSV ingestion.
- Lag/calendar feature engineering and seeded Random Forest forecasting.
- Chronological holdout evaluation against a seasonal-naive baseline, with empirical error ranges.
- Deterministic synthetic solar and wind demo datasets.
- FastAPI health, demo, and uploaded-history forecast endpoints.
- Responsive browser dashboard with charts, KPIs, forecast table, and CSV upload.
- Unit and API tests, multi-version GitHub Actions CI, Ruff lint configuration, Dockerfile, and Compose configuration.
- Setup, architecture, security, configuration, deployment, and troubleshooting documentation.
