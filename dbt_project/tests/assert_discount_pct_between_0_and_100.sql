-- Confirms our assumption that discount_pct is a percentage (0-100), not a fraction. Returns offending rows.
select order_item_id, discount_pct
from {{ ref('stg_order_items') }}
where discount_pct < 0 or discount_pct > 100
