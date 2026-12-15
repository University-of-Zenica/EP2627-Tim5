with customer_sales as (
    select
        customers.customer_key,
        customers.first_name,
        customers.last_name,
        cast(coalesce(sum(sales.realized_revenue_amount), 0) as numeric(18, 2)) as total_spent_amount,
        count(distinct sales.order_id) as completed_order_count
    from {{ ref('dim_customers') }} as customers
    left join {{ ref('fct_sales') }} as sales
        on customers.customer_key = sales.customer_key
        and sales.order_status = 'completed'
    group by customers.customer_key, customers.first_name, customers.last_name
)

select
    customer_sales.*,
    rank() over (order by total_spent_amount desc) as customer_spending_rank,
    rank() over (order by completed_order_count desc) as customer_order_count_rank
from customer_sales
