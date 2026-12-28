# REGIN Engineering Roadmap

This roadmap is based on the inspected application: a Python/FastAPI forecasting service, in-memory hourly CSV ingestion, a static analyst dashboard, a Random Forest forecasting pipeline, Docker packaging, and GitHub Actions CI.

## Completed engineering wave

- [x] Historical generation analytics: energy estimate, distribution statistics, hourly profile, daily energy, zero-output share, and hourly ramp diagnostics.
- [x] Forecast-evaluation transparency: prediction bias, error reduction against the seasonal-naive baseline, model metadata, and observed holdout interval coverage.
- [x] Operational request IDs, request lifecycle logs, aggregate route/status counters, and a bounded latency sample window.
- [x] Dedicated uploaded-data analytics API and an integrated dashboard generation-profile view.
- [x] Explicit HTTP 413 handling for oversized CSV uploads.
- [x] CI on feature-branch pushes, runtime dependency auditing, and container-build verification.
- [x] Dependabot update configuration and operations documentation.

## Prioritized next opportunities

The following items are proposals, not implemented capabilities. They require additional requirements, operational ownership, and (where relevant) infrastructure.

### Data and asset engineering

1. Define an asset registry for site identity, technology, rated capacity, timezone, and commissioning metadata.
2. Add versioned dataset manifests with source, units, time zone, extraction window, and content hashes.
3. Provide optional database-backed dataset metadata and forecast-run persistence with explicit retention controls.
4. Add ingestion adapters for approved SCADA, historian, and energy-management exports.
5. Add configurable, auditable resampling and gap-treatment pipelines rather than silently imputing irregular data.
6. Add plant-level data-quality rules for sensor outages, frozen values, invalid operating ranges, and curtailment flags.

### Forecasting and model governance

7. Add rolling-origin backtesting across multiple seasonal evaluation windows.
8. Add asset-aware model selection and benchmark comparisons beyond the seasonal-naive baseline.
9. Evaluate quantile regression or other calibrated probabilistic forecasting methods.
10. Add model artifact/version tracking with reproducible training metadata and dependency fingerprints.
11. Add forecast drift and residual monitoring with configurable thresholds and evidence windows.
12. Add an approval-controlled retraining workflow with model promotion and rollback records.
13. Add forecast reconciliation for plant, portfolio, and regional aggregation.
14. Add weather and numerical-weather-prediction features only through sourced, timestamp-aligned datasets with licensing and availability checks.

### API, security, and governance

15. Add authenticated analyst identities through an approved OIDC provider or trusted identity proxy.
16. Add role-based authorization and tenant/site-level access checks after identity requirements are defined.
17. Add durable audit events for dataset access, forecast creation, downloads, and administrative changes.
18. Add gateway-level rate limits, request quotas, and abuse controls.
19. Add explicit data retention, deletion, and export policies before introducing persistence.
20. Add API contract versioning and client compatibility tests as new consumers are introduced.

### Reliability, operations, and scale

21. Move request metrics to a shared Prometheus-compatible backend for multi-worker and multi-instance deployments.
22. Define service-level indicators and objectives for latency, availability, forecast completion, and ingestion failures.
23. Add alert routing and operational runbooks for sustained failures and data-quality degradation.
24. Add queued asynchronous forecast jobs for large datasets or concurrent analyst workloads.
25. Add database backup/restore procedures and disaster-recovery exercises if persistence is adopted.
26. Add container SBOM generation, image vulnerability scanning, and signed release artifacts.
27. Add capacity and load testing with representative, non-sensitive datasets.
28. Add deployment automation only after a target environment, network boundary, identity model, and secrets process are approved.

## Sequencing guidance

Prioritize asset metadata and dataset lineage before integrating external telemetry or weather services. Establish rolling-origin evaluation and model governance before automated retraining. Introduce authentication, persistence, shared telemetry, and deployment automation only with explicit operational owners and security controls.
