# Data model

Every table has an `account_id`, so the demo and a Stripe account can share one
DuckDB file.

## Raw

`accounts`, `customers`, `prices`, `subscriptions`, `invoices` and
`invoice_lines`, with Stripe's ids and amounts in the smallest currency unit.

## Marts

| Table | One row per | Holds |
| --- | --- | --- |
| `fct_customer_mrr` | customer and month | MRR and how it changed |
| `fct_monthly_revenue` | month | every company-level number on the dashboard |
| `fct_cohort_retention` | starting month and months since | customers and revenue left |
| `fct_risk_signals` | customer and reason | points behind the risk score |
| `dim_customers` | customer who has paid | current plan, MRR and risk |
| `fct_invoices` | issued invoice | amount, status and date |

## Checks

`dbt build` fails if:

- a month's new, expansion, reactivation, contraction and churn don't add up to
  its change in MRR
- the customers' MRR doesn't add up to the company's MRR
- gross retention leaves the 0 to 100% range
- a table has two rows for the same key

`tests/test_worked_example.py` also runs a small set of invoices through the
whole pipeline and compares the result with numbers worked out by hand.
