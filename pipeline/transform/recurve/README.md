# Transform

dbt turns raw Stripe-shaped demo data into dashboard marts.

## Layers

- staging: clean and cast raw tables while preserving `tenant_id`.
- intermediate: expand active subscription periods into customer-month MRR.
- marts: customers, plans, dates, invoice facts, MRR movement facts, and risk scores.

## Run

```bash
uv run dbt deps --project-dir pipeline/transform/recurve
uv run dbt build --project-dir pipeline/transform/recurve --profiles-dir pipeline/transform/recurve
```

## Quality Tests

- no missing tenant IDs
- tenant isolation
- MRR movement reconciliation
- no negative MRR
- accepted values for movement and risk fields
