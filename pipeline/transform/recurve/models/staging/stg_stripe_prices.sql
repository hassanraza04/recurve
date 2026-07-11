select
    tenant_id,
    id as price_id,
    nickname,
    product,
    tier,
    cast(unit_amount as integer) as unit_amount,
    currency,
    recurring_interval,
    cast(created as date) as created_date
from {{ source('stripe_raw', 'prices') }}
