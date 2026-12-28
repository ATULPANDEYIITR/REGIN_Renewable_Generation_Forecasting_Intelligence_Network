"""Bounded, process-local operational request metrics."""

from __future__ import annotations

import math
from collections import Counter, deque
from threading import Lock


class RequestMetrics:
    """Thread-safe request counters and a bounded latency sample window.

    Metrics are deliberately process-local and in-memory. They are useful for a
    single-worker analyst service, but are not a replacement for shared telemetry
    in a multi-worker or multi-instance deployment.
    """

    def __init__(self, max_latency_samples: int = 512) -> None:
        if isinstance(max_latency_samples, bool) or max_latency_samples < 1:
            raise ValueError("max_latency_samples must be a positive integer")
        self._lock = Lock()
        self._max_latency_samples = max_latency_samples
        self._requests_total = 0
        self._status_counts: Counter[str] = Counter()
        self._route_counts: Counter[str] = Counter()
        self._latencies_ms: deque[float] = deque(maxlen=max_latency_samples)

    def record(self, route: str, status_code: int, duration_ms: float) -> None:
        """Record one completed request using a route template, not a raw URL."""
        if not route or not isinstance(route, str):
            route = "unmatched"
        if isinstance(status_code, bool) or not 100 <= int(status_code) <= 599:
            raise ValueError("status_code must be an HTTP status code")
        latency = float(duration_ms)
        if not math.isfinite(latency) or latency < 0:
            raise ValueError("duration_ms must be a finite non-negative number")

        with self._lock:
            self._requests_total += 1
            self._status_counts[str(int(status_code))] += 1
            self._route_counts[route] += 1
            self._latencies_ms.append(latency)

    @staticmethod
    def _percentile(values: list[float], percentile: float) -> float:
        if not values:
            return 0.0
        ordered = sorted(values)
        index = max(0, min(len(ordered) - 1, math.ceil(percentile * len(ordered)) - 1))
        return round(ordered[index], 3)

    def snapshot(self) -> dict:
        """Return a JSON-safe point-in-time snapshot of the process metrics."""
        with self._lock:
            latencies = list(self._latencies_ms)
            return {
                "scope": "process-local",
                "requests_total": self._requests_total,
                "status_codes": dict(sorted(self._status_counts.items())),
                "route_counts": dict(sorted(self._route_counts.items())),
                "latency_window": {
                    "sample_count": len(latencies),
                    "maximum_samples": self._max_latency_samples,
                    "p50_ms": self._percentile(latencies, 0.50),
                    "p95_ms": self._percentile(latencies, 0.95),
                    "maximum_ms": round(max(latencies), 3) if latencies else 0.0,
                },
            }


request_metrics = RequestMetrics()
