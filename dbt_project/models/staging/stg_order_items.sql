-- Missing unit_price falls back to the CURRENT product price (documented in docs/data_quality.md).
-- ASSUMPTION: discount_pct is a percentage from 0 to 100 (e.g. 10 = 10%). A test below checks this.
select
    i.order_item_id, i.order_id, i.product_id, i.quantity,
    coalesce(i.unit_price, p.unit_price)   as unit_price,
    coalesce(i.discount_pct, 0)            as discount_pct,
    coalesce(i.discount_pct, 0) / 100.0    as discount_rate,
    (i.quantity > 0)                       as is_valid_quantity,
    i.updated_at
from {{ source('staging', 'order_items') }} i
left join {{ source('staging', 'products') }} p on p.product_id = i.product_id
