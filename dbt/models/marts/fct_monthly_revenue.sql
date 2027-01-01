with totals as (
    select
        account_id,
        month,
        sum(previous_mrr) as starting_mrr,
        sum(mrr_change) filter (where movement = 'new') as new_mrr,
        sum(mrr_change) filter (where movement = 'expansion') as expansion_mrr,
        sum(mrr_change) filter (where movement = 'reactivation') as reactivation_mrr,
        sum(mrr_change) filter (where movement = 'contraction') as contraction_mrr,
        sum(mrr_change) filter (where movement = 'churn') as churned_mrr,
        sum(mrr) as ending_mrr,
        count(*) filter (where previous_mrr > 0) as starting_customers,
        count(*) filter (where movement = 'new') as new_customers,
        count(*) filter (where movement = 'reactivation') as reactivated_customers,
        count(*) filter (where movement = 'churn') as churned_customers,
        count(*) filter (where mrr > 0) as ending_customers,
        sum(mrr_12_months_ago) as base_mrr,
        sum(mrr) filter (where mrr_12_months_ago > 0) as base_mrr_now,
        sum(least(mrr, mrr_12_months_ago)) filter (where mrr_12_months_ago > 0) as base_mrr_kept
    from {{ ref('fct_customer_mrr') }}
    group by account_id, month
)

select
    account_id,
    month,
    starting_mrr,
    coalesce(new_mrr, 0) as new_mrr,
    coalesce(expansion_mrr, 0) as expansion_mrr,
    coalesce(reactivation_mrr, 0) as reactivation_mrr,
    coalesce(contraction_mrr, 0) as contraction_mrr,
    coalesce(churned_mrr, 0) as churned_mrr,
    ending_mrr,
    starting_customers,
    new_customers,
    reactivated_customers,
    churned_customers,
    ending_customers,
    -- Retention compares customers from 12 months ago with what they pay now.
    round(base_mrr_now / nullif(base_mrr, 0), 4) as net_revenue_retention,
    round(base_mrr_kept / nullif(base_mrr, 0), 4) as gross_revenue_retention,
    round(churned_customers / nullif(starting_customers, 0), 4) as customer_churn_rate
from totals
