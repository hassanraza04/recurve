# Architecture

```text
demo company ─┐
              ├─> raw tables ─> dbt ─> marts ─┬─> demo.json ─> static site
Stripe test ──┘      (DuckDB)                 └─> API ───────> live dashboard
```

1. **Load.** `recurve demo` simulates a company month by month. `recurve
   import-stripe` reads a Stripe test account. Both write the same raw tables,
   in one transaction, and replace only their own account's rows.
2. **Calculate.** dbt turns invoice lines into monthly revenue. No other code
   calculates a metric.
3. **Read.** `recurve/metrics.py` only selects from the marts. The API and the
   demo export both use it.
4. **Show.** The dashboard is built from `web/src/data/demo.json`, or reads the
   API when `RECURVE_API_URL` is set. If the API fails, the page shows an error.
   It never falls back to demo numbers.

## Choices

- **Invoice lines, not subscriptions.** A Stripe subscription only shows its
  current state. Past upgrades, discounts and seat counts are in the invoices,
  so that is where MRR history comes from.
- **One DuckDB file.** The data fits on a laptop, and a reviewer can run
  everything without a database server.
- **Each account has its own "as of" date.** The demo always ends on
  Dec 31, 2026, so its numbers don't change from day to day.
- **The public demo has no server.** It is plain files with nothing to attack,
  pay for or keep awake.
- **Stripe stays local.** The key comes from the environment, must be a test
  key, and is used only to read.

## Daily refresh

The Dagster job in `recurve/orchestration.py` imports the Stripe test account
and rebuilds the marts every day at 6:00.

```bash
uv run --extra dagster dagster dev -m recurve.orchestration
```
