
with source as (
    select * from {{ source('raw', 'order_items') }}
)

select
    cast(nullif(trim(order_item_id::text), '') as integer) as order_item_id,
    cast(nullif(trim(order_id::text), '') as integer) as order_id,
    cast(nullif(trim(product_id::text), '') as integer) as product_id,
    cast(nullif(trim(quantity::text), '') as integer) as quantity,
    cast(nullif(trim(unit_price::text), '') as numeric(12,2)) as unit_price,
    cast(nullif(trim(discount_amount::text), '') as numeric(12,2)) as discount_amount

from source
