-- Grain: one row per product_id, with its category folded in (denormalised for easy reporting).
select
    {{ surrogate_key('p.product_id') }} as product_key,
    p.product_id, p.sku, p.product_name,
    coalesce(c.category_name, 'Unknown') as category_name,
    p.list_price, p.unit_cost, p.is_active, p.has_valid_pricing
from {{ ref('stg_products') }} p
left join {{ ref('stg_categories') }} c on c.category_id = p.category_id
