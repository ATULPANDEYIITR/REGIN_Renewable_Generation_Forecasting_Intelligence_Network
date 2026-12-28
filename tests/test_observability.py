"""Tests for bounded process-local request metrics."""

import pytest

from regin.observability import RequestMetrics


def test_metrics_track_requests_routes_statuses_and_latency() -> None:
    metrics = RequestMetrics(max_latency_samples=3)
    metrics.record("/api/v1/health", 200, 12.0)
    metrics.record("/api/v1/forecast", 422, 25.0)
    metrics.record("/api/v1/health", 200, 4.0)
    metrics.record("/api/v1/health", 200, 8.0)

    result = metrics.snapshot()

    assert result["requests_total"] == 4
    assert result["status_codes"] == {"200": 3, "422": 1}
    assert result["route_counts"]["/api/v1/health"] == 3
    assert result["latency_window"]["sample_count"] == 3
    assert result["latency_window"]["p50_ms"] == 8.0
    assert result["latency_window"]["p95_ms"] == 25.0


def test_metrics_reject_invalid_latency() -> None:
    metrics = RequestMetrics()
    with pytest.raises(ValueError, match="finite non-negative"):
        metrics.record("/api/v1/health", 200, float("inf"))


def test_metrics_snapshot_is_empty_when_no_requests_exist() -> None:
    result = RequestMetrics().snapshot()

    assert result["requests_total"] == 0
    assert result["latency_window"]["sample_count"] == 0
    assert result["latency_window"]["p95_ms"] == 0.0
