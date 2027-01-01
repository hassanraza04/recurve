select
    account_id,
    id as subscription_id,
    customer_id,
    status,
    start_date as started_at,
    trial_end as trial_ends_at,
    cancel_at as cancels_at,
    canceled_at,
    ended_at
from {{ source('raw', 'subscriptions') }}
