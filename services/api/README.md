# Data API

FastAPI serves read-only dashboard metrics.

## Modes

- `RECURVE_METRICS_MODE=static`: hosted demo mode. Reads `demo_metrics.json`.
- `RECURVE_METRICS_MODE=duckdb`: local proof mode. Reads dbt marts from DuckDB.

Static mode only serves `tenant_id=demo`.

## Run

```bash
uv run uvicorn services.api.app.main:app --reload --port 8000
```

## Endpoints

| Method | Path | Status |
| --- | --- | --- |
| GET | `/health` | done |
| GET | `/v1/metrics/{tenant_id}/overview` | done |
| GET | `/v1/metrics/{tenant_id}/movement` | done |
| GET | `/v1/metrics/{tenant_id}/cohorts` | done |
| GET | `/v1/metrics/{tenant_id}/at-risk` | done |
| GET | `/v1/metrics/{tenant_id}/lineage` | done |
| POST | `/v1/connect` | future |
| POST | `/v1/run/{tenant_id}` | local Dagster path |
