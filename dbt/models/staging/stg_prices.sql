select
    prices.account_id,
    prices.id as price_id,
    coalesce(prices.product_name, prices.id) as plan_name,
    prices.unit_amount / accounts.minor_units as unit_amount,
    prices."interval" as billing_interval,
    -- How many months one billing period covers. Null for one-off prices.
    prices.interval_count * case prices."interval"
        when 'year' then 12
        when 'month' then 1
        when 'week' then 12 / 52.0
        when 'day' then 12 / 365.0
    end as period_months,
    coalesce(prices.usage_type, 'licensed') = 'metered' as is_metered
from {{ source('raw', 'prices') }} as prices
inner join {{ ref('stg_accounts') }} as accounts
    on prices.account_id = accounts.account_id
