select address_id, customer_id, lower(trim(address_type)) as address_type, trim(street) as street,
       initcap(trim(city)) as city, upper(trim(state)) as state, trim(postal_code) as postal_code, updated_at
from {{ source('staging', 'addresses') }}
