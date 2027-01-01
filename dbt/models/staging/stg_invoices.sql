select
    invoices.account_id,
    invoices.id as invoice_id,
    invoices.customer_id,
    invoices.status,
    invoices.created as created_at,
    invoices.paid_at,
    invoices.attempt_count,
    cast(invoices.amount_due / accounts.minor_units as decimal(18, 2)) as amount_due,
    cast(invoices.amount_paid / accounts.minor_units as decimal(18, 2)) as amount_paid
from {{ source('raw', 'invoices') }} as invoices
inner join {{ ref('stg_accounts') }} as accounts
    on invoices.account_id = accounts.account_id
