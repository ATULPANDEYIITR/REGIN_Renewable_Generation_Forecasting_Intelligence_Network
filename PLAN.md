# REGIN Delivery Plan

## Product objective

Deliver a maintainable, locally runnable renewable-generation forecasting service with an accessible browser dashboard, validated hourly CSV ingestion, reproducible solar/wind demonstrations, transparent time-ordered evaluation, and deployable packaging. The system is advisory only; it does not issue dispatch or control commands.

## Definition of done

- [ ] Preserve the starting revision and document the baseline.
- [ ] Provide deterministic solar and wind sample scenarios without external credentials.
- [ ] Validate uploads for schema, row/byte limits, timestamp quality, hourly cadence, finite values, and non-negative generation.
- [ ] Train and evaluate a forecasting model using a chronological holdout and compare it with a seasonal-naive baseline.
- [ ] Produce bounded non-negative forecasts with clearly described empirical uncertainty ranges.
- [ ] Expose health, demo, and CSV forecast endpoints with useful error responses.
- [ ] Deliver a responsive, keyboard-accessible dashboard with chart, KPIs, forecast table, and upload flow.
- [ ] Add unit and API tests for normal paths, invalid data, and horizon boundaries.
- [ ] Add CI for linting and tests across supported Python versions.
- [ ] Document setup, input schema, API, configuration, architecture, deployment, and troubleshooting.
- [ ] Provide a non-root container image and local Compose configuration.
- [ ] Verify tests and quality checks locally and inspect GitHub Actions results after push.
- [ ] Keep PROGRESS.md accurate; do not claim a cloud deployment without credentials and a configured target.

## Prioritized milestones

1. **Baseline and preservation:** verify repository access, capture the original commit, inspect files/history/issues/PRs, and record execution constraints.
2. **Forecasting core:** implement strict data validation, feature engineering, time-ordered model evaluation, recursive forecasts, and deterministic demo data.
3. **Application experience:** expose the forecasting workflows through a FastAPI API and a responsive dashboard.
4. **Quality and security:** add boundary tests, upload limits, security headers, lint/format rules, and CI.
5. **Delivery and operations:** add packaging, container configuration, architecture and user documentation, changelog, and final verification.

## Decisions

- Hourly UTC series is the supported input cadence for this first production increment. Non-hourly data is rejected rather than silently resampled.
- The model uses only generation history and calendar features. Future exogenous data is not fabricated.
- A seeded Random Forest is the first model; its chronological holdout is compared with a 24-hour seasonal-naive baseline.
- The dashboard and API run locally without paid services, credentials, external APIs, or frontend CDNs.
- The repository currently declares no license; this work does not add or change one.
