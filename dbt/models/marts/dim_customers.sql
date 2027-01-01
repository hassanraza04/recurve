with latest as (
    select
        mrr.account_id,
        mrr.customer_id,
        mrr.first_month,
        mrr.mrr
    from {{ ref('fct_customer_mrr') }} as mrr
    inner join {{ ref('stg_accounts') }} as accounts
        on
            mrr.account_id = accounts.account_id
            and mrr.month = date_trunc('month', accounts.as_of)
),

plans as (
    select
        lines.account_id,
        lines.customer_id,
        prices.plan_name,
        prices.billing_interval
    from {{ ref('int_line_mrr') }} as lines
    inner join {{ ref('stg_prices') }} as prices
        on
            lines.account_id = prices.account_id
            and lines.price_id = prices.price_id
    where lines.mrr > 0
    qualify row_number() over (
        partition by lines.account_id, lines.customer_id
        order by lines.period_start desc, lines.mrr desc, lines.invoice_line_id desc
    ) = 1
),

risk as (
    select
        account_id,
        customer_id,
        least(100, sum(points)) as risk_score
    from {{ ref('fct_risk_signals') }}
    group by account_id, customer_id
)

-- Only customers who have paid at least once. Trials that never converted are left out.
select
    customers.account_id,
    customers.customer_id,
    customers.customer_name,
    customers.country,
    plans.plan_name,
    plans.billing_interval,
    latest.first_month,
    latest.mrr,
    coalesce(risk.risk_score, 0) as risk_score,
    case
        when latest.mrr = 0 then 'churned'
        when risk.risk_score >= 50 then 'high'
        when risk.risk_score >= 25 then 'medium'
        when risk.risk_score > 0 then 'low'
        else 'none'
    end as risk_band
from {{ ref('stg_customers') }} as customers
inner join latest
    on
        customers.account_id = latest.account_id
        and customers.customer_id = latest.customer_id
inner join plans
    on
        customers.account_id = plans.account_id
        and customers.customer_id = plans.customer_id
left join risk
    on
        customers.account_id = risk.account_id
        and customers.customer_id = risk.customer_id
