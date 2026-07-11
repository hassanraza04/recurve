select
    invoices.tenant_id,
    invoices.invoice_id as invoice_key,
    invoices.customer_id as customer_key,
    cast(strftime(invoices.created_date, '%Y%m%d') as integer) as date_key,
    invoices.amount_due as amount,
    invoices.status,
    invoices.paid
from {{ ref('stg_stripe_invoices') }} as invoices
