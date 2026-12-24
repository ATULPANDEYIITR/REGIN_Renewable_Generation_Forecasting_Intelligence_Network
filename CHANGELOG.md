# Changelog

All notable project changes are documented here.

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

### Notes

- Forecasts are advisory and must not be treated as autonomous operating commands.
- The repository's licensing status is unchanged.
