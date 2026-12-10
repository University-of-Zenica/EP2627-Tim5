
with product_sales as (
    select
        product_key,
        sum(
            case
                when order_status = 'completed' then quantity
                else 0
                end
        ) as total_sold_quantity,

        sum(realized_revenue_amount) as total_revenue_amount,

        count(
            distinct case
                         when order_status = 'completed' then order_id
            end
        ) as completed_order_count

    from {{ ref('fct_sales') }}
    group by product_key
),

     product_performance as (
         select
             products.product_key,
             products.product_name,
             products.category,
             products.unit_price,
             products.is_active,

             coalesce(sales.total_sold_quantity, 0) as total_sold_quantity,
             coalesce(sales.total_revenue_amount, 0)::numeric(18, 2) as total_revenue_amount,
             coalesce(sales.completed_order_count, 0) as completed_order_count

         from {{ ref('dim_products') }} as products
    left join product_sales as sales
on products.product_key = sales.product_key
    )

select
    product_key,
    product_name,
    category,
    unit_price,
    is_active,
    total_sold_quantity,
    total_revenue_amount,
    completed_order_count,

    sum(total_sold_quantity) over (
        partition by category
    ) as category_total_sold_quantity,

    sum(total_revenue_amount) over (
        partition by category
    ) as category_total_revenue_amount,

    rank() over (
        order by total_sold_quantity desc
    ) as product_quantity_rank,

    rank() over (
        order by total_revenue_amount desc
    ) as product_revenue_rank,

    rank() over (
        partition by category
        order by total_sold_quantity desc
    ) as category_quantity_rank

from product_performance
