select distinct
    customer_id,
    customer_name,
    customer_email,
    customer_phone,
    segment,
    country,
    city,
    state,
    postal_code,
    region
from {{ ref('stg_orders') }}
