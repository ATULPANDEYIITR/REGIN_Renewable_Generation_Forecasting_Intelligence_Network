"""HTTP-level tests for health, analytics, demo, and uploaded-history workflows."""

from fastapi.testclient import TestClient

from regin.api import app
from regin.sample_data import generate_demo_history

client = TestClient(app)


def test_health_endpoint_has_security_and_request_id_headers() -> None:
    response = client.get("/api/v1/health", headers={"X-Request-ID": "trace-test-123"})
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["x-request-id"] == "trace-test-123"


def test_operational_metrics_endpoint_returns_process_counters() -> None:
    response = client.get("/api/v1/ops/metrics")
    assert response.status_code == 200
    body = response.json()
    assert body["scope"] == "process-local"
    assert body["requests_total"] >= 1
    assert body["latency_window"]["sample_count"] >= 1
    assert "/api/v1/health" in body["route_counts"]


def test_dashboard_is_served() -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "REGIN" in response.text
    assert "default-src 'self'" in response.headers["content-security-policy"]


def test_demo_endpoint_returns_forecast_and_profile() -> None:
    response = client.get("/api/v1/demo", params={"asset": "solar", "horizon": 6})
    assert response.status_code == 200
    body = response.json()
    assert body["asset"] == "solar"
    assert len(body["forecast"]) == 6
    assert "baseline_metrics" in body
    assert body["data_profile"]["observations"] == 90 * 24


def test_analytics_endpoint_returns_generation_summary() -> None:
    csv_bytes = generate_demo_history("wind", days=30).to_csv(index=False).encode("utf-8")
    response = client.post(
        "/api/v1/analytics",
        files={"file": ("history.csv", csv_bytes, "text/csv")},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["observations"] == 30 * 24
    assert body["energy"]["estimated_total_mwh"] > 0
    assert len(body["mean_generation_by_utc_hour"]) == 24


def test_upload_endpoint_returns_forecast() -> None:
    csv_bytes = generate_demo_history("wind", days=30).to_csv(index=False).encode("utf-8")
    response = client.post(
        "/api/v1/forecast?horizon=3",
        files={"file": ("history.csv", csv_bytes, "text/csv")},
    )
    assert response.status_code == 200
    assert response.json()["asset"] == "uploaded"
    assert len(response.json()["forecast"]) == 3
    assert "data_profile" in response.json()


def test_upload_rejects_non_csv_filename() -> None:
    response = client.post(
        "/api/v1/forecast",
        files={"file": ("history.txt", b"timestamp,generation_mw\n", "text/plain")},
    )
    assert response.status_code == 415


def test_upload_rejects_invalid_csv_content() -> None:
    response = client.post(
        "/api/v1/forecast",
        files={"file": ("history.csv", b"not,a,valid,schema\n1,2,3,4\n", "text/csv")},
    )
    assert response.status_code == 422
    assert "detail" in response.json()


def test_upload_rejects_oversized_csv(monkeypatch) -> None:
    monkeypatch.setattr("regin.api.MAX_UPLOAD_BYTES", 12)
    response = client.post(
        "/api/v1/forecast",
        files={"file": ("history.csv", b"timestamp,generation_mw\n", "text/csv")},
    )
    assert response.status_code == 413


def test_demo_rejects_horizon_over_limit() -> None:
    response = client.get("/api/v1/demo", params={"asset": "solar", "horizon": 169})
    assert response.status_code == 422
