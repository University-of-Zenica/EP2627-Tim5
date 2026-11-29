with source as (
    select * from {{ source('raw', 'customers') }}
)

select
    cast(nullif(trim(customer_id::text), '') as integer) as customer_id,
    nullif(trim(first_name), '') as first_name,
    nullif(trim(last_name), '') as last_name,
    lower(nullif(trim(email), '')) as email,
    nullif(trim(city), '') as city,
    nullif(trim(country), '') as country,
    cast(nullif(trim(created_at::text), '') as date) as created_at
from source
