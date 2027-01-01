-- Why a paying customer might leave. One row per customer and reason.
with paying as (
    select
        mrr.account_id,
        mrr.customer_id,
        accounts.as_of
    from {{ ref('fct_customer_mrr') }} as mrr
    inner join {{ ref('stg_accounts') }} as accounts
        on
            mrr.account_id = accounts.account_id
            and mrr.month = date_trunc('month', accounts.as_of)
    where mrr.mrr > 0
),

cancelling as (
    select
        paying.account_id,
        paying.customer_id,
        'cancelling' as signal,
        60 as points,
        min(subscriptions.cancels_at) as signal_at
    from paying
    inner join {{ ref('stg_subscriptions') }} as subscriptions
        on
            paying.account_id = subscriptions.account_id
            and paying.customer_id = subscriptions.customer_id
    where
        subscriptions.ended_at is null
        and subscriptions.cancels_at > paying.as_of
    group by paying.account_id, paying.customer_id
),

unpaid as (
    select
        paying.account_id,
        paying.customer_id,
        'unpaid_invoice' as signal,
        least(50, 20 + 15 * count(*)) as points,
        min(invoices.created_at) as signal_at
    from paying
    inner join {{ ref('stg_invoices') }} as invoices
        on
            paying.account_id = invoices.account_id
            and paying.customer_id = invoices.customer_id
    where
        invoices.status in ('open', 'uncollectible')
        and invoices.attempt_count > 0
        and invoices.amount_due > invoices.amount_paid
        and invoices.created_at > paying.as_of - interval 90 day
    group by paying.account_id, paying.customer_id
),

downgraded as (
    select
        paying.account_id,
        paying.customer_id,
        'downgraded' as signal,
        25 as points,
        cast(max(mrr.month) as timestamp) as signal_at
    from paying
    inner join {{ ref('fct_customer_mrr') }} as mrr
        on
            paying.account_id = mrr.account_id
            and paying.customer_id = mrr.customer_id
    where
        mrr.movement = 'contraction'
        and mrr.month > paying.as_of - interval 3 month
    group by paying.account_id, paying.customer_id
),

late_before as (
    select
        paying.account_id,
        paying.customer_id,
        'late_payments' as signal,
        15 as points,
        max(invoices.created_at) as signal_at
    from paying
    inner join {{ ref('stg_invoices') }} as invoices
        on
            paying.account_id = invoices.account_id
            and paying.customer_id = invoices.customer_id
    where
        invoices.status = 'paid'
        and invoices.attempt_count > 1
        and invoices.created_at > paying.as_of - interval 180 day
    group by paying.account_id, paying.customer_id
)

select * from cancelling
union all
select * from unpaid
union all
select * from downgraded
union all
select * from late_before
