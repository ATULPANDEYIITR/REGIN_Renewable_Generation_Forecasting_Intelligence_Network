"""HTTP-level tests for health, demo, and uploaded-history workflows."""

from fastapi.testclient import TestClient

from regin.api import app
from regin.sample_data import generate_demo_history

client = TestClient(app)


def test_health_endpoint_has_security_headers() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"


def test_dashboard_is_served() -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "REGIN" in response.text
    assert "default-src 'self'" in response.headers["content-security-policy"]


def test_demo_endpoint_returns_forecast() -> None:
    response = client.get("/api/v1/demo", params={"asset": "solar", "horizon": 6})
    assert response.status_code == 200
    body = response.json()
    assert body["asset"] == "solar"
    assert len(body["forecast"]) == 6
    assert "baseline_metrics" in body


def test_upload_endpoint_returns_forecast() -> None:
    csv_bytes = generate_demo_history("wind", days=30).to_csv(index=False).encode("utf-8")
    response = client.post(
        "/api/v1/forecast?horizon=3",
        files={"file": ("history.csv", csv_bytes, "text/csv")},
    )
    assert response.status_code == 200
    assert response.json()["asset"] == "uploaded"
    assert len(response.json()["forecast"]) == 3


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


def test_demo_rejects_horizon_over_limit() -> None:
    response = client.get("/api/v1/demo", params={"asset": "solar", "horizon": 169})
    assert response.status_code == 422
