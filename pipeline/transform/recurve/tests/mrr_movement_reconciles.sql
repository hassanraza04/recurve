with monthly as (
    select
        tenant_id,
        month_date,
        sum(mrr) as ending_mrr,
        sum(mrr_delta) as movement_delta
    from {{ ref('fct_mrr_monthly') }}
    group by 1, 2
),

with_previous as (
    select
        tenant_id,
        month_date,
        ending_mrr,
        movement_delta,
        lag(ending_mrr, 1, 0) over (
            partition by tenant_id
            order by month_date
        ) as starting_mrr
    from monthly
)

select *
from with_previous
where abs(movement_delta - (ending_mrr - starting_mrr)) > 0.001
