select
    tenant_id,
    id as customer_id,
    email,
    name,
    company,
    country,
    cast(created as date) as created_date,
    metadata_segment
from {{ source('stripe_raw', 'customers') }}
