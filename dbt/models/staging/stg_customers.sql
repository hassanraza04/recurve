select
    account_id,
    id as customer_id,
    coalesce(nullif(name, ''), nullif(email, ''), id) as customer_name,
    country,
    created as created_at
from {{ source('raw', 'customers') }}
