with monthly as (
    select
        tenant_id,
        customer_id,
        month_date,
        mrr,
        lag(mrr, 1, 0) over (
            partition by tenant_id, customer_id
            order by month_date
        ) as prev_mrr,
        sum(case when mrr > 0 then 1 else 0 end) over (
            partition by tenant_id, customer_id
            order by month_date
            rows between unbounded preceding and 1 preceding
        ) as prior_active_months
    from {{ ref('int_customer_month_mrr') }}
),

classified as (
    select
        tenant_id,
        customer_id as customer_key,
        month_date,
        cast(strftime(month_date, '%Y%m%d') as integer) as month_date_key,
        mrr,
        prev_mrr,
        mrr - prev_mrr as mrr_delta,
        case
            when prev_mrr = 0 and mrr > 0 and coalesce(prior_active_months, 0) = 0 then 'new'
            when
                prev_mrr = 0 and mrr > 0 and coalesce(prior_active_months, 0) > 0
                then 'reactivation'
            when mrr > prev_mrr then 'expansion'
            when mrr < prev_mrr and mrr > 0 then 'contraction'
            when mrr = 0 and prev_mrr > 0 then 'churn'
            else 'flat'
        end as movement_type
    from monthly
)

select
    tenant_id,
    customer_key,
    month_date_key,
    month_date,
    movement_type,
    mrr_delta,
    greatest(mrr, 0) as mrr,
    greatest(prev_mrr, 0) as prev_mrr
from classified
