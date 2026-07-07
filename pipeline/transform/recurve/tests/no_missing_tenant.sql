select 'dim_customer' as model_name
from {{ ref('dim_customer') }}
where tenant_id is null

union all

select 'dim_plan' as model_name
from {{ ref('dim_plan') }}
where tenant_id is null

union all

select 'fct_mrr_monthly' as model_name
from {{ ref('fct_mrr_monthly') }}
where tenant_id is null

union all

select 'fct_invoice' as model_name
from {{ ref('fct_invoice') }}
where tenant_id is null

union all

select 'mart_risk_scores' as model_name
from {{ ref('mart_risk_scores') }}
where tenant_id is null
