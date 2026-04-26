select
    o.order_id,
    o.order_date,
    o.ship_date,
    o.customer_id,
    c.customer_name,
    c.segment,
    c.country,
    c.region,
    o.category,
    o.sub_category,
    o.product_name,
    o.sales as gross_sales,
    o.quantity,
    o.discount,
    o.profit,
    case when o.profit < 0 then 1 else 0 end as loss_order_flag
from {{ ref('stg_orders') }} o
left join {{ ref('dim_customers') }} c using (customer_id)
