select
    tenant_id,
    price_id as plan_key,
    nickname as plan_name,
    recurring_interval as billing_interval,
    tier,
    unit_amount / 100.0 as unit_amount
from {{ ref('stg_stripe_prices') }}
