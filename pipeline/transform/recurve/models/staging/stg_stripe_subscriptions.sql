select
    tenant_id,
    id as subscription_id,
    customer_id,
    status,
    price_id,
    cast(quantity as integer) as quantity,
    cast(start_date as date) as start_date,
    cast(end_date as date) as end_date,
    nullif(canceled_at, '')::date as canceled_at,
    cast(current_period_start as date) as current_period_start,
    cast(current_period_end as date) as current_period_end,
    metadata_event
from {{ source('stripe_raw', 'subscriptions') }}
