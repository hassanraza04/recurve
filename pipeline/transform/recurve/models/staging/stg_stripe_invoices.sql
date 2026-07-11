select
    tenant_id,
    id as invoice_id,
    customer_id,
    subscription_id,
    status,
    paid = 'true' as paid,
    cast(amount_due as integer) / 100.0 as amount_due,
    cast(amount_paid as integer) / 100.0 as amount_paid,
    currency,
    cast(created as date) as created_date,
    cast(period_start as date) as period_start,
    cast(period_end as date) as period_end
from {{ source('stripe_raw', 'invoices') }}
