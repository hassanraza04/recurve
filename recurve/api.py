"""Read-only HTTP API over the marts."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from recurve.metrics import Metrics, UnknownAccount, WarehouseNotReady
from recurve.warehouse import warehouse_path


def create_app(metrics: Metrics | None = None) -> FastAPI:
    source = metrics or Metrics(warehouse_path())
    app = FastAPI(title="Recurve", summary="Subscription revenue metrics.")

    @app.exception_handler(UnknownAccount)
    def unknown_account(_: Request, exc: UnknownAccount) -> JSONResponse:
        return JSONResponse({"detail": f"No data for account {exc}."}, status_code=404)

    @app.exception_handler(WarehouseNotReady)
    def not_ready(_: Request, exc: WarehouseNotReady) -> JSONResponse:
        return JSONResponse({"detail": str(exc)}, status_code=503)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/v1/accounts")
    def accounts() -> list[dict[str, Any]]:
        return source.accounts()

    @app.get("/v1/accounts/{account_id}")
    def account(account_id: str) -> dict[str, Any]:
        return source.account(account_id)

    @app.get("/v1/accounts/{account_id}/revenue")
    def revenue(account_id: str) -> list[dict[str, Any]]:
        return source.revenue(account_id)

    @app.get("/v1/accounts/{account_id}/cohorts")
    def cohorts(account_id: str) -> list[dict[str, Any]]:
        return source.cohorts(account_id)

    @app.get("/v1/accounts/{account_id}/customers")
    def customers(account_id: str) -> list[dict[str, Any]]:
        return source.customers(account_id)

    @app.get("/v1/accounts/{account_id}/sources")
    def sources(account_id: str) -> list[dict[str, Any]]:
        return source.sources(account_id)

    return app
