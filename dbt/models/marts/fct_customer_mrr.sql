with changes as (
    select
        account_id,
        customer_id,
        first_month,
        month,
        mrr,
        lag(mrr, 1, 0) over customer_months as previous_mrr,
        lag(mrr, 12) over customer_months as mrr_12_months_ago
    from {{ ref('int_customer_month_mrr') }}
    window customer_months as (
        partition by account_id, customer_id
        order by month
    )
)

select
    account_id,
    customer_id,
    first_month,
    month,
    mrr,
    previous_mrr,
    mrr_12_months_ago,
    mrr - previous_mrr as mrr_change,
    case
        when mrr = previous_mrr then 'none'
        when month = first_month then 'new'
        when previous_mrr = 0 then 'reactivation'
        when mrr = 0 then 'churn'
        when mrr > previous_mrr then 'expansion'
        else 'contraction'
    end as movement
from changes
