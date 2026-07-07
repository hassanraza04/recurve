# Orchestration

Dagster runs the local demo pipeline by tenant partition.

## Assets

- `stripe_raw`: writes deterministic demo raw tables to DuckDB for `tenant_id=demo`.
- `dbt_marts`: runs dbt build against the local DuckDB warehouse.
- `churn_scores`: records that v1 risk scores are built by `mart_risk_scores`.

## Run

```bash
cd pipeline/orchestration
uv run dagster dev -m recurve_orchestration.definitions
```

Add the `demo` dynamic partition in Dagster, then materialize the assets.
