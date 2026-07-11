with customers as (
    select
        tenant_id,
        customer_id,
        cast(date_trunc('month', created_date) as date) as signup_month
    from {{ ref('stg_stripe_customers') }}
),

customer_months as (
    select
        customers.tenant_id,
        customers.customer_id,
        cast(month_spine.month_date as date) as month_date
    from customers
    cross join lateral generate_series(
        customers.signup_month,
        date '2026-06-01',
        interval '1 month'
    ) as month_spine (month_date)
),

active_subscription_mrr as (
    select
        subscriptions.tenant_id,
        subscriptions.customer_id,
        cast(month_spine.month_date as date) as month_date,
        sum(prices.unit_amount * subscriptions.quantity / 100.0) as mrr
    from {{ ref('stg_stripe_subscriptions') }} as subscriptions
    inner join {{ ref('stg_stripe_prices') }} as prices
        on
            subscriptions.tenant_id = prices.tenant_id
            and subscriptions.price_id = prices.price_id
    cross join
        lateral generate_series(
            cast(date_trunc('month', subscriptions.start_date) as date),
            cast(date_trunc('month', subscriptions.end_date) as date),
            interval '1 month'
        ) as month_spine (month_date)
    where subscriptions.status = 'active'
    group by 1, 2, 3
)

select
    customer_months.tenant_id,
    customer_months.customer_id,
    customer_months.month_date,
    coalesce(active_subscription_mrr.mrr, 0) as mrr
from customer_months
left join active_subscription_mrr
    on
        customer_months.tenant_id = active_subscription_mrr.tenant_id
        and customer_months.customer_id = active_subscription_mrr.customer_id
        and customer_months.month_date = active_subscription_mrr.month_date
