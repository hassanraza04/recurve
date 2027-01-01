select
    account_id,
    invoice_id,
    customer_id,
    status,
    created_at,
    paid_at,
    attempt_count,
    amount_due,
    amount_paid
from {{ ref('stg_invoices') }}
where
    status not in ('draft', 'void')
    and amount_due > 0
