with months as (
    select
        date_trunc('month', full_date)::date as month_start
    from {{ ref('dim_date') }}
    group by date_trunc('month', full_date)::date
),

monthly_sales as (
    select
        months.month_start,
        sum(
            case
                when sales.order_status = 'completed' then sales.realized_revenue_amount
                else 0
            end
        ) as monthly_revenue_amount,
        count(distinct case when sales.order_status = 'completed' then sales.order_id end)
            as completed_order_count
    from {{ ref('fct_sales') }} as sales
    inner join {{ ref('dim_date') }} as dates on sales.date_key = dates.date_key
    inner join months on date_trunc('month', dates.full_date)::date = months.month_start
    group by months.month_start
),

monthly_revenue as (
    select
        months.month_start,
        coalesce(monthly_sales.monthly_revenue_amount, 0)::numeric(18, 2) as monthly_revenue_amount,
        coalesce(monthly_sales.completed_order_count, 0)::integer as completed_order_count
    from months
    left join monthly_sales on months.month_start = monthly_sales.month_start
),

revenue_comparison as (
    select
        monthly_revenue.*,
        lag(monthly_revenue_amount) over (order by month_start) as previous_month_revenue_amount
    from monthly_revenue
)

select
    month_start,
    monthly_revenue_amount,
    completed_order_count,
    previous_month_revenue_amount,
    case
        when previous_month_revenue_amount is null or previous_month_revenue_amount = 0 then null
        else round(
            (monthly_revenue_amount - previous_month_revenue_amount)
            / previous_month_revenue_amount * 100,
            2
        )
    end as revenue_change_percentage
from revenue_comparison
