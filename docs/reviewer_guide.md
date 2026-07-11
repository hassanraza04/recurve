# Reviewer Guide

Recurve is built for a hiring reviewer to inspect quickly.

## What To Look At First

1. Open the hosted demo or run the web app locally.
2. Check the four dashboard sections: overview, movement, cohorts, and at-risk.
3. Read `docs/metrics.md` for the metric rules.
4. Inspect the dbt marts under `pipeline/transform/recurve/models/marts`.
5. Run the local proof path when the toolchain is installed.

## Local Proof Path

```bash
uv sync
uv run python -m pipeline.ingest.seed_billing --warehouse data/local/recurve.duckdb
uv run dbt deps --project-dir pipeline/transform/recurve
uv run dbt build --project-dir pipeline/transform/recurve --profiles-dir pipeline/transform/recurve
RECURVE_METRICS_MODE=duckdb uv run uvicorn services.api.app.main:app --reload --port 8000
```

In another terminal:

```bash
cd web
npm install
npm run dev
```

## Quality Signals

- Demo data is deterministic.
- Every raw and mart row that belongs to a tenant carries `tenant_id`.
- dbt tests check tenant presence, tenant isolation, non-negative MRR, and MRR movement reconciliation.
- The hosted API is read-only and only serves the `demo` tenant.
- The risk score is explainable and does not claim to be trained ML.
