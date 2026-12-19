select
    order_id, customer_id, shipping_address_id,
       case lower(trim(status))
        when 'complete' then 'completed'
        else lower(trim(status))
    end                                  as status,
    total_amount,
    order_date,
    cast(order_date as date)             as order_date_day,
    updated_at
from {{ source('staging', 'orders') }}
