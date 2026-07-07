select
    tenant_id,
    id as subscription_item_id,
    subscription_id,
    price_id,
    cast(quantity as integer) as quantity,
    cast(created as date) as created_date
from {{ source('stripe_raw', 'subscription_items') }}
