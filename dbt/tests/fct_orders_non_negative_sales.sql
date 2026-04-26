select *
from {{ ref('fct_orders') }}
where gross_sales < 0
