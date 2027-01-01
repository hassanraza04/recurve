# Recurve

Recurve turns Stripe billing data into the numbers a subscription business runs
on: MRR, what moved it, who stays and who might leave.

**[Open the demo](https://hassanraza04.github.io/recurve/)**. It shows a made-up company.

![Overview page: MRR grew 73% in 12 months](docs/images/overview.png)

| Where the change came from | Who stays |
| --- | --- |
| ![Movement page with a revenue bridge](docs/images/movement.png) | ![Cohorts page with a retention table](docs/images/cohorts.png) |

## How it works

Raw billing data goes into DuckDB, and dbt calculates every metric from the
invoice lines. The dashboard and the API only read the results. If a month's
movements don't add up to its change in MRR, the build fails.

- [Metrics](docs/metrics.md): what each number means and how it's worked out
- [Data model](docs/data_model.md): the tables and their checks
- [Architecture](docs/architecture.md): the parts and why they are there

Built with Python, DuckDB, dbt, FastAPI, Next.js and TypeScript.

## Run it

You need [uv](https://docs.astral.sh/uv/) and Node 22.

```bash
uv run recurve demo        # load the demo company and build its metrics
cd web && npm install && npm run dev
```

Open http://localhost:3000.

## Use a Stripe test account

Only test keys work. The key is used to read, and is never saved.

```bash
export STRIPE_API_KEY=sk_test_...
uv run recurve import-stripe
uv run recurve serve
```

Then point the dashboard at the API, in another terminal:

```bash
cd web && RECURVE_API_URL=http://localhost:8000 npm run dev
```

The import is tested against sample responses written from Stripe's API
reference. See its [known limits](docs/metrics.md#known-limits-of-the-stripe-import).

## Checks

```bash
uv run ruff check . && uv run sqlfluff lint dbt/models dbt/tests
uv run pytest
cd web && npm run lint && npm run typecheck && npm test
npx playwright install chromium && npm run build && npm run e2e
```

After changing a model or the demo company, run `uv run recurve demo` and
`uv run recurve export` to update the dashboard's data.
