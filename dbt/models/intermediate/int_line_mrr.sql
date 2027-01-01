-- What each subscription invoice line is worth per month.
--
-- A regular line is its discounted amount spread over the billing period. A
-- proration only bills part of a period, so its value comes from the list price.
-- Credits are kept at zero: a credit with no matching charge means the item was
-- removed.
with billed as (
    select
        lines.account_id,
        subscriptions.customer_id,
        lines.subscription_id,
        lines.subscription_item_id,
        lines.invoice_line_id,
        lines.price_id,
        lines.period_start,
        lines.period_end,
        lines.amount,
        lines.is_proration,
        lines.quantity,
        prices.unit_amount,
        prices.period_months,
        subscriptions.ended_at,
        case
            when lines.amount = 0 then 0
            else 1 - lines.discount_amount / lines.amount
        end as share_after_discount
    from {{ ref('stg_invoice_lines') }} as lines
    inner join {{ ref('stg_invoices') }} as invoices
        on
            lines.account_id = invoices.account_id
            and lines.invoice_id = invoices.invoice_id
    inner join {{ ref('stg_subscriptions') }} as subscriptions
        on
            lines.account_id = subscriptions.account_id
            and lines.subscription_id = subscriptions.subscription_id
    inner join {{ ref('stg_prices') }} as prices
        on
            lines.account_id = prices.account_id
            and lines.price_id = prices.price_id
    where
        invoices.status != 'void'
        and lines.subscription_item_id is not null
        and prices.period_months is not null
        and not prices.is_metered
)

select
    account_id,
    customer_id,
    subscription_id,
    subscription_item_id,
    invoice_line_id,
    price_id,
    period_start,
    period_end,
    ended_at,
    amount,
    cast(
        case
            when amount <= 0 then 0
            when is_proration then unit_amount * quantity * share_after_discount / period_months
            else amount * share_after_discount / period_months
        end as decimal(18, 2)
    ) as mrr
from billed
