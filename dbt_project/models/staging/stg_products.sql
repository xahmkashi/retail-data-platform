select
    product_id, category_id,
    upper(trim(sku))                     as sku,
    trim(product_name)                   as product_name,
    unit_price                           as list_price,
    cost_price                           as unit_cost,
    is_active,
    (unit_price > 0 and cost_price <= unit_price) as has_valid_pricing,   -- flag; analysts decide what to do
    updated_at
from {{ source('staging', 'products') }}
