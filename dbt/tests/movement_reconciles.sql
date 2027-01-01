-- Each month starts where the last one ended, and the movements explain the change.
with months as (
    select
        *,
        lag(ending_mrr, 1, 0) over (
            partition by account_id
            order by month
        ) as previous_ending_mrr
    from {{ ref('fct_monthly_revenue') }}
)

select *
from months
where
    starting_mrr != previous_ending_mrr
    or ending_mrr
    != starting_mrr + new_mrr + expansion_mrr + reactivation_mrr + contraction_mrr + churned_mrr
