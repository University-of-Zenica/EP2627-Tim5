select
    sales.order_item_id,
    sales.order_id,
    sales.order_status,
    dates.full_date,
    products.category,
    products.product_name,
    sales.quantity,
    sales.realized_revenue_amount
from {{ ref('fct_sales') }} as sales
inner join {{ ref('dim_date') }} as dates
    on sales.date_key = dates.date_key
inner join {{ ref('dim_products') }} as products
    on sales.product_key = products.product_key
