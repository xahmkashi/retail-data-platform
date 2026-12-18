select
    address_id, customer_id,
    lower(trim(address_type))            as address_type,
    trim(address_line)                   as address_line,
    initcap(trim(city))                  as city,
    upper(trim(state))                   as state,
    upper(trim(country))                 as country,
    trim(postal_code)                    as postal_code,
    coalesce(is_default, false)          as is_default,
    updated_at
from {{ source('staging', 'addresses') }}
