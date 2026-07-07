select
    tenant_id,
    price_id as plan_key,
    nickname as name,
    recurring_interval as interval,
    unit_amount / 100.0 as unit_amount,
    tier
from {{ ref('stg_stripe_prices') }}
