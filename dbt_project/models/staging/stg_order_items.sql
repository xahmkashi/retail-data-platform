-- Missing unit_price falls back to the CURRENT product price (documented in docs/data_quality.md).
select
    i.order_item_id, i.order_id, i.product_id, i.quantity,
    coalesce(i.unit_price, p.price)     as unit_price,
    coalesce(i.discount, 0)             as discount,
    (i.quantity > 0)                    as is_valid_quantity,
    i.updated_at
from {{ source('staging', 'order_items') }} i
left join {{ source('staging', 'products') }} p on p.product_id = i.product_id
