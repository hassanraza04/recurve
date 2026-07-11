from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from services.api.app.main import create_app


@pytest.fixture()
def static_client() -> TestClient:
    fixture_path = Path(__file__).parent / "fixtures" / "demo_metrics.json"
    app = create_app(
        {
            "metrics_mode": "static",
            "static_metrics_path": str(fixture_path),
            "environment": "test",
        }
    )
    return TestClient(app)


def test_static_overview_returns_demo_payload(static_client: TestClient) -> None:
    response = static_client.get("/v1/metrics/demo/overview")

    assert response.status_code == 200
    body = response.json()
    assert body["tenant_id"] == "demo"
    assert body["current"]["mrr"] == 128400
    assert body["current"]["arr"] == 1540800
    assert body["current"]["risk_weighted_mrr"] == 18450


def test_static_mode_rejects_non_demo_tenants(static_client: TestClient) -> None:
    response = static_client.get("/v1/metrics/other/overview")

    assert response.status_code == 404
    assert response.json()["detail"] == "The hosted demo only serves tenant 'demo'."


def test_static_metric_endpoints_share_contract(static_client: TestClient) -> None:
    endpoints = [
        "movement",
        "cohorts",
        "at-risk",
        "lineage",
    ]

    for endpoint in endpoints:
        response = static_client.get(f"/v1/metrics/demo/{endpoint}")
        assert response.status_code == 200
        assert response.json()["tenant_id"] == "demo"
