
with source as (
    select * from {{ source('raw', 'orders') }}
)

select
    cast(nullif(trim(order_id::text), '') as integer) as order_id,
    cast(nullif(trim(customer_id::text), '') as integer) as customer_id,
    cast(nullif(trim(order_date::text), '') as date) as order_date,
    lower(nullif(trim(status), '')) as status

from source
