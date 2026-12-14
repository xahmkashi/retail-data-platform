select
    product_id, category_id, trim(name) as product_name, price, cost,
    (price > 0 and cost <= price) as has_valid_pricing,   -- flag, so analysts can decide what to do
    updated_at
from {{ source('staging', 'products') }}
