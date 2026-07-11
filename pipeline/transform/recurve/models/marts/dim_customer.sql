select
    tenant_id,
    customer_id as customer_key,
    customer_id as stripe_id,
    company,
    metadata_segment as plan_tier,
    created_date as signup_date,
    country,
    exists(
        select 1
        from {{ ref('int_customer_month_mrr') }} as mrr
        where
            mrr.tenant_id = customers.tenant_id
            and mrr.customer_id = customers.customer_id
            and mrr.month_date = date '2026-06-01'
            and mrr.mrr > 0
    ) as is_active,
    created_date as valid_from,
    null::date as valid_to
from {{ ref('stg_stripe_customers') }} as customers
