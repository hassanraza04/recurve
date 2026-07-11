with current_accounts as (
    select
        mrr.tenant_id,
        mrr.customer_key,
        customers.company,
        mrr.mrr,
        mrr.prev_mrr
    from {{ ref('fct_mrr_monthly') }} as mrr
    inner join {{ ref('dim_customer') }} as customers
        on
            mrr.tenant_id = customers.tenant_id
            and mrr.customer_key = customers.customer_key
    where
        mrr.month_date = date '2026-06-01'
        and mrr.mrr > 0
),

recent_invoices as (
    select
        invoices.tenant_id,
        invoices.customer_key,
        sum(case when not invoices.paid then 1 else 0 end) as failed_invoice_count
    from {{ ref('fct_invoice') }} as invoices
    inner join {{ ref('dim_date') }} as dates
        on invoices.date_key = dates.date_key
    where dates.month_start >= date '2026-03-01'
    group by 1, 2
),

scored as (
    select
        current_accounts.tenant_id,
        current_accounts.customer_key,
        current_accounts.company,
        current_accounts.mrr,
        least(
            100,
            coalesce(recent_invoices.failed_invoice_count, 0) * 25
            + case when current_accounts.mrr < current_accounts.prev_mrr then 30 else 0 end
            + case when current_accounts.mrr >= 499 then 12 else 0 end
            + case
                when
                    coalesce(recent_invoices.failed_invoice_count, 0) = 0
                    and current_accounts.mrr >= current_accounts.prev_mrr
                    then 8
                else 0
            end
        ) as risk_score,
        coalesce(recent_invoices.failed_invoice_count, 0) as failed_invoice_count,
        current_accounts.mrr < current_accounts.prev_mrr as has_recent_contraction
    from current_accounts
    left join recent_invoices
        on
            current_accounts.tenant_id = recent_invoices.tenant_id
            and current_accounts.customer_key = recent_invoices.customer_key
)

select
    tenant_id,
    customer_key,
    risk_score,
    mrr as mrr_at_risk,
    date '2026-06-01' as score_date,
    case
        when risk_score >= 70 then 'high'
        when risk_score >= 35 then 'medium'
        else 'low'
    end as risk_band,
    trim(
        both ','
        from concat(
            case when failed_invoice_count > 0 then 'failed invoice,' else '' end,
            case when has_recent_contraction then 'recent contraction,' else '' end,
            case when mrr >= 499 then 'large account,' else '' end,
            case
                when failed_invoice_count = 0 and not has_recent_contraction then 'watchlist,'
                else ''
            end
        )
    ) as reason_codes
from scored
