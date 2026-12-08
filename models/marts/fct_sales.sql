select
    order_item_id,
    order_id,
    order_status,
    cast(to_char(order_date, 'YYYYMMDD') as integer) as date_key,
    customer_id as customer_key,
    product_id as product_key,
    quantity,
    unit_price,
    discount_amount,
    gross_amount as gross_revenue_amount,
    net_amount as net_revenue_amount,
    realized_revenue_amount,
    cast(null as numeric(12, 2)) as cost_amount
from {{ ref('int_sales_order_items') }}
