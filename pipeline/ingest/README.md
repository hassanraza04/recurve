# Ingest

The current v1 path uses deterministic Stripe-shaped demo data.

## Files

- `seed_billing.py`: builds raw customers, prices, subscriptions, subscription items, and invoices.
- `demo_metrics.py`: builds hosted static metrics JSON from the raw demo dataset.
- `stripe_source.py`: placeholder for future Stripe test-mode ingest.

## Commands

Write raw demo tables to DuckDB:

```bash
uv run python -m pipeline.ingest.seed_billing --warehouse data/local/recurve.duckdb
```

Export hosted static metrics:

```bash
uv run python -m pipeline.ingest.seed_billing --export-json services/api/app/static/demo_metrics.json
```

The generator always includes `demo` and `benchmark` tenants so dbt can test tenant isolation.
