select
    account_id,
    name as account_name,
    source,
    currency,
    minor_units,
    as_of
from {{ source('raw', 'accounts') }}
