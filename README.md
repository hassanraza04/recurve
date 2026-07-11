# Recurve

**Know your recurring revenue cold.**

Recurve is a portfolio-grade SaaS analytics demo for subscription revenue. It
turns Stripe-shaped billing data into MRR, ARR, movement waterfalls, cohort
retention, NRR, and explainable account risk.

The public demo is read-only and uses deterministic synthetic data. The local
path proves the data engineering flow with DuckDB, dbt, FastAPI, and Next.js.

## Status

- [x] P0: repo, design tokens, environment, reproducible stack, CI
- [x] P1: deterministic demo seeder with two tenants
- [x] P2: dbt staging, marts, and quality tests
- [x] P3: read-only FastAPI metrics API
- [x] P4: revenue core dashboard
- [x] P5: explainable risk score heuristic
- [x] P6: free hosted demo plan and reviewer docs
- [ ] P7: deploy, screenshots, and final audit

## Product Shape

- Public hosted demo with no login.
- Hosted FastAPI backend serves static read-only demo metrics.
- Local mode writes raw demo data to DuckDB and builds marts with dbt.
- Stripe test-mode ingest is optional future work.
- Live Stripe keys are not supported in this version.

## Architecture

See [docs/architecture.md](docs/architecture.md), [docs/data_model.md](docs/data_model.md),
and [docs/metrics.md](docs/metrics.md).

```text
Next.js dashboard
  calls
FastAPI read-only metrics API
  reads from static JSON for hosted demo
  reads from DuckDB marts for local proof
  backed by
Deterministic raw Stripe-shaped data
  transformed by
dbt staging, intermediate models, and marts
```

## Local Development

Requires uv, Node, npm, and Docker if you want Postgres.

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

The hosted-demo JSON can be regenerated with:

```bash
uv run python -m pipeline.ingest.seed_billing --export-json services/api/app/static/demo_metrics.json
cp services/api/app/static/demo_metrics.json web/src/data/demo_metrics.json
```

## Checks

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest -q
uv run dbt parse --project-dir pipeline/transform/recurve --profiles-dir pipeline/transform/recurve
cd web && npm run lint && npm run build
```

## Repo Layout

| Path | What |
| --- | --- |
| `web/` | Next.js dashboard and hosted fallback data |
| `services/api/` | FastAPI read-only metrics API |
| `pipeline/ingest/` | deterministic Stripe-shaped demo data |
| `pipeline/transform/` | dbt staging, intermediate models, marts, and tests |
| `pipeline/orchestration/` | Dagster local demo pipeline |
| `pipeline/ml/` | deferred trained ML notes |
| `infra/postgres/` | control-plane schema for future auth and connect work |
| `docs/` | architecture, data model, metrics, deployment, and review guide |

Built by Hassan Raza.
