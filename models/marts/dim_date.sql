with date_bounds as (
    select
        date_trunc('year', min(order_date)::timestamp) as start_date,
        date_trunc('year', max(order_date)::timestamp) + interval '1 year' - interval '1 day' as end_date
    from {{ ref('stg_orders') }}
),

calendar as (
    select cast(calendar_date as date) as full_date
    from date_bounds
    cross join lateral generate_series(start_date, end_date, interval '1 day') as dates(calendar_date)
)

select
    cast(to_char(full_date, 'YYYYMMDD') as integer) as date_key,
    full_date,
    cast(extract(day from full_date) as integer) as day,
    cast(extract(month from full_date) as integer) as month,
    cast(extract(quarter from full_date) as integer) as quarter,
    cast(extract(year from full_date) as integer) as year
from calendar
