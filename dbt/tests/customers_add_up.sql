-- The customer list and the monthly totals must agree on current MRR.
with latest as (
    select
        account_id,
        arg_max(ending_mrr, month) as ending_mrr
    from {{ ref('fct_monthly_revenue') }}
    group by account_id
),

customers as (
    select
        account_id,
        sum(mrr) as mrr
    from {{ ref('dim_customers') }}
    group by account_id
)

select latest.account_id
from latest
left join customers
    on latest.account_id = customers.account_id
where latest.ending_mrr is distinct from customers.mrr
