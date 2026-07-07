# Metric Contract

Recurve uses deterministic demo data for the public portfolio demo. The same raw
tables can be written into DuckDB and transformed by dbt for local review.

## Core Metrics

- MRR: end-of-month active recurring revenue.
- ARR: MRR multiplied by 12.
- Net New MRR: new plus expansion minus contraction minus churn plus reactivation.
- Logo Churn: churned logos divided by active logos at the start of the month.
- GRR: retained revenue from the prior month divided by prior month revenue.
- NRR: retained plus expanded revenue from the prior month divided by prior month revenue.
- ARPA: MRR divided by active customers.

## Movement Types

- New: a customer has MRR for the first time.
- Expansion: a customer has more MRR than the prior month.
- Contraction: a customer has less MRR than the prior month, but remains active.
- Churn: a customer had MRR last month and has zero MRR this month.
- Reactivation: a customer had churned before and now has MRR again.
- Flat: no movement.

## Risk Score

Risk score is an explainable 0 to 100 heuristic in v1. It is not trained ML.

Inputs:

- Failed invoices in the last four months.
- Recent contraction.
- Large account size.
- Watchlist baseline for otherwise active accounts.

The dashboard shows reason codes with each account so the score is auditable.
