-- One row per account and month, with the moment that month is measured at:
-- its last second, or the as-of time for a month still in progress.
with bounds as (
    select
        lines.account_id,
        date_trunc('month', min(lines.period_start)) as first_month
    from {{ ref('int_line_mrr') }} as lines
    where lines.mrr > 0
    group by lines.account_id
),

months as (
    select
        bounds.account_id,
        accounts.as_of,
        unnest(
            generate_series(
                bounds.first_month,
                date_trunc('month', accounts.as_of),
                interval 1 month
            )
        ) as month_start
    from bounds
    inner join {{ ref('stg_accounts') }} as accounts
        on bounds.account_id = accounts.account_id
)

select
    account_id,
    cast(month_start as date) as month,
    least(month_start + interval 1 month - interval 1 second, as_of) as measured_at
from months
