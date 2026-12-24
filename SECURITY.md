# Security Policy

## Supported versions

Security fixes are applied to the current default branch.

## Reporting a vulnerability

Please do not publish exploit details in a public issue. Contact the repository owner through the private contact route available on the GitHub profile. Include the affected file or endpoint, impact, and a minimal reproduction. Do not include real plant telemetry, personal information, or credentials in a report.

## Deployment guidance

REGIN is intended as a local analyst workspace by default. It does not implement user authentication or authorization. Before exposing it beyond a trusted workstation, place it behind an authenticated HTTPS reverse proxy and apply network access restrictions. Uploaded CSV data is processed in memory and is not persisted by REGIN.
