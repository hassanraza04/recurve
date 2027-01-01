-- MRR per customer at each month end, from the customer's first paid month on.
with lines_in_force as (
    select
        months.account_id,
        months.month,
        lines.customer_id,
        lines.mrr
    from {{ ref('int_months') }} as months
    inner join {{ ref('int_line_mrr') }} as lines
        on
            months.account_id = lines.account_id
            and months.measured_at >= lines.period_start
            and months.measured_at < lines.period_end
            and (lines.ended_at is null or months.measured_at < lines.ended_at)
    -- A plan change leaves the old line running next to the new one. The line
    -- that started last is the current one.
    qualify row_number() over (
        partition by months.account_id, months.month, lines.subscription_item_id
        order by lines.period_start desc, lines.amount desc, lines.invoice_line_id desc
    ) = 1
),

paying as (
    select
        account_id,
        customer_id,
        month,
        sum(mrr) as mrr
    from lines_in_force
    group by account_id, customer_id, month
    having sum(mrr) > 0
),

first_paid as (
    select
        account_id,
        customer_id,
        min(month) as first_month
    from paying
    group by account_id, customer_id
)

select
    first_paid.account_id,
    first_paid.customer_id,
    first_paid.first_month,
    months.month,
    coalesce(paying.mrr, 0) as mrr
from first_paid
inner join {{ ref('int_months') }} as months
    on
        first_paid.account_id = months.account_id
        and first_paid.first_month <= months.month
left join paying
    on
        first_paid.account_id = paying.account_id
        and first_paid.customer_id = paying.customer_id
        and months.month = paying.month
