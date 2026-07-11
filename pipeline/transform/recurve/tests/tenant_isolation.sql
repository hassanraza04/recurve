select customer_key
from {{ ref('fct_mrr_monthly') }}
group by customer_key
having count(distinct tenant_id) > 1
