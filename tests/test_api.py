from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from recurve.api import create_app
from recurve.metrics import Metrics


@pytest.fixture(scope="module")
def client(metrics: Metrics) -> TestClient:
    return TestClient(create_app(metrics))


def test_serves_what_the_marts_say(client: TestClient, metrics: Metrics) -> None:
    assert client.get("/v1/accounts/demo").json()["currency"] == "usd"
    for section in ("revenue", "cohorts", "customers", "sources"):
        response = client.get(f"/v1/accounts/demo/{section}")
        assert response.status_code == 200
        assert response.json() == getattr(metrics, section)("demo")


def test_unknown_account(client: TestClient) -> None:
    response = client.get("/v1/accounts/nobody/revenue")
    assert response.status_code == 404
    assert response.json() == {"detail": "No data for account nobody."}


def test_missing_warehouse(tmp_path: Path) -> None:
    client = TestClient(create_app(Metrics(tmp_path / "missing.duckdb")))
    response = client.get("/v1/accounts")
    assert response.status_code == 503
    assert "recurve demo" in response.json()["detail"]
