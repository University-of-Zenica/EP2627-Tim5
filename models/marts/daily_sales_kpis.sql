with daily_sales as (
    select
        date_key,
        sum(case when order_status = 'completed' then realized_revenue_amount else 0 end) as daily_revenue_amount,
        count(distinct case when order_status = 'completed' then order_id end) as completed_order_count,
        case
            when count(distinct case when order_status = 'completed' then order_id end) = 0 then 0::numeric
            when count(*) filter (where order_status = 'completed' and cost_amount is null) > 0 then null::numeric
            else sum(realized_revenue_amount - cost_amount) filter (where order_status = 'completed')
        end as daily_profit_amount
    from {{ ref('fct_sales') }}
    group by date_key
)

select
    dates.date_key,
    coalesce(daily_sales.daily_revenue_amount, 0)::numeric(18, 2) as daily_revenue_amount,
    coalesce(daily_sales.completed_order_count, 0)::integer as completed_order_count,
    round(
        daily_sales.daily_revenue_amount / nullif(daily_sales.completed_order_count, 0),
        2
    ) as average_order_value_amount,
    daily_sales.daily_profit_amount::numeric(18, 2) as daily_profit_amount
from {{ ref('dim_date') }} as dates
left join daily_sales on dates.date_key = daily_sales.date_key
