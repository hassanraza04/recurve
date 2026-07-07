"""Recurve Data API."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .config import Settings, get_settings
from .metrics import HostedDemoTenantError, build_metrics_repository


class ConnectRequest(BaseModel):
    tenant_id: str = Field(..., description="Tenant the connection belongs to.")
    restricted_key: str = Field(..., min_length=10)
    mode: str = Field("test", pattern="^(test|live)$")


def create_app(settings_override: dict[str, Any] | None = None) -> FastAPI:
    settings = Settings(**settings_override) if settings_override else get_settings()
    metrics = build_metrics_repository(
        settings.metrics_mode,
        settings.warehouse_path,
        settings.static_metrics_path,
    )

    app = FastAPI(
        title="Recurve Data API",
        version="0.1.0",
        summary="Tenant-scoped subscription-revenue metrics.",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

    @app.get("/health", tags=["meta"])
    def health() -> dict[str, str]:
        return {"status": "ok", "environment": settings.environment}

    @app.post("/v1/connect", tags=["connections"], status_code=status.HTTP_501_NOT_IMPLEMENTED)
    def connect(_: ConnectRequest) -> None:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Stripe test-mode connect is optional after the core demo.",
        )

    @app.post("/v1/run/{tenant_id}", tags=["pipeline"], status_code=status.HTTP_501_NOT_IMPLEMENTED)
    def run(tenant_id: str) -> None:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail=f"Pipeline runs are local-only for tenant '{tenant_id}' in this version.",
        )

    @app.get("/v1/metrics/{tenant_id}/overview", tags=["metrics"])
    def metrics_overview(tenant_id: str) -> dict[str, Any]:
        return _safe_response(lambda: metrics.overview(tenant_id))

    @app.get("/v1/metrics/{tenant_id}/movement", tags=["metrics"])
    def metrics_movement(tenant_id: str) -> dict[str, Any]:
        return _safe_response(lambda: metrics.movement(tenant_id))

    @app.get("/v1/metrics/{tenant_id}/cohorts", tags=["metrics"])
    def metrics_cohorts(tenant_id: str) -> dict[str, Any]:
        return _safe_response(lambda: metrics.cohorts(tenant_id))

    @app.get("/v1/metrics/{tenant_id}/at-risk", tags=["metrics"])
    def metrics_at_risk(tenant_id: str) -> dict[str, Any]:
        return _safe_response(lambda: metrics.at_risk(tenant_id))

    @app.get("/v1/metrics/{tenant_id}/lineage", tags=["metrics"])
    def metrics_lineage(tenant_id: str) -> dict[str, Any]:
        return _safe_response(lambda: metrics.lineage(tenant_id))

    return app


def _safe_response(loader: Any) -> dict[str, Any]:
    try:
        return loader()
    except HostedDemoTenantError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Demo metrics JSON is missing. Run the export command first.",
        ) from exc
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc


app = create_app()
