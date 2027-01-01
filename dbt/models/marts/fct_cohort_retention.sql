-- Customers grouped by the month they first paid.
with cohorts as (
    select
        account_id,
        first_month as cohort_month,
        date_diff('month', first_month, month) as months_since_start,
        count(*) filter (where mrr > 0) as customers,
        sum(mrr) as mrr
    from {{ ref('fct_customer_mrr') }}
    group by account_id, first_month, month
)

select
    account_id,
    cohort_month,
    months_since_start,
    customers,
    mrr,
    round(customers / first_value(customers) over cohort_months, 4) as customer_retention,
    round(mrr / first_value(mrr) over cohort_months, 4) as revenue_retention
from cohorts
window cohort_months as (
    partition by account_id, cohort_month
    order by months_since_start
)
