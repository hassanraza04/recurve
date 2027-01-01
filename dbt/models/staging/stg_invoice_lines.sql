select
    lines.account_id,
    lines.id as invoice_line_id,
    lines.invoice_id,
    lines.subscription_id,
    lines.subscription_item_id,
    lines.price_id,
    lines.quantity,
    lines.amount / accounts.minor_units as amount,
    lines.discount_amount / accounts.minor_units as discount_amount,
    lines.proration as is_proration,
    lines.period_start,
    lines.period_end
from {{ source('raw', 'invoice_lines') }} as lines
inner join {{ ref('stg_accounts') }} as accounts
    on lines.account_id = accounts.account_id
