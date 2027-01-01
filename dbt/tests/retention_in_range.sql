select *
from {{ ref('fct_monthly_revenue') }}
where
    gross_revenue_retention not between 0 and 1
    or net_revenue_retention < gross_revenue_retention
    or customer_churn_rate not between 0 and 1
