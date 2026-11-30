with order_lines as (
    select
        items.order_item_id,
        items.order_id,
        orders.order_date,
        orders.status as order_status,
        orders.customer_id,
        customers.city as customer_city,
        customers.country as customer_country,
        items.product_id,
        products.product_name,
        products.category as product_category,
        items.quantity,
        items.unit_price,
        coalesce(items.discount_amount, 0.00) as discount_amount,
        items.quantity * items.unit_price as gross_amount
    from {{ ref('stg_order_items') }} as items
    left join {{ ref('stg_orders') }} as orders on items.order_id = orders.order_id
    left join {{ ref('stg_customers') }} as customers on orders.customer_id = customers.customer_id
    left join {{ ref('stg_products') }} as products on items.product_id = products.product_id
),

line_amounts as (
    select
        order_lines.*,
        gross_amount - discount_amount as net_amount
    from order_lines
)

select
    line_amounts.*,
    case when order_status = 'completed' then net_amount else 0.00 end as realized_revenue_amount
from line_amounts
