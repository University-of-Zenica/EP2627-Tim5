with source as (
    select * from {{ source('raw', 'products') }}
)

select
    cast(nullif(trim(product_id::text), '') as integer) as product_id,
    nullif(trim(product_name), '') as product_name,
    nullif(trim(category), '') as category,
    cast(nullif(trim(unit_price::text), '') as numeric(12, 2)) as unit_price,
    cast(nullif(trim(is_active::text), '') as boolean) as is_active
from source
