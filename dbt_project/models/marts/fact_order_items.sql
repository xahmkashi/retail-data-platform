{{ config(
    materialized='incremental',
    unique_key='order_item_id',
    incremental_strategy='delete+insert',
    on_schema_change='fail'
) }}
-- GRAIN: one row per order line item (order_item_id).
-- Incremental: only reprocess lines whose item OR parent order changed since the last run
-- (order status lives on the order, so an order update must refresh its lines too).
select
    i.order_item_id,
    i.order_id,
    {{ surrogate_key('o.customer_id') }}           as customer_key,
    {{ surrogate_key('i.product_id') }}            as product_key,
    cast(to_char(o.order_date, 'YYYYMMDD') as int) as date_key,
    o.status                                       as order_status,
    (o.status in ({% for s in var('revenue_statuses') %}'{{ s }}'{{ ',' if not loop.last }}{% endfor %})) as is_revenue_order,
    i.quantity,
    i.unit_price,
    i.discount_pct,
    round(i.quantity * i.unit_price * (1 - i.discount_rate), 2) as line_revenue,
    round(i.quantity * coalesce(p.unit_cost, 0), 2)             as line_cost,
    greatest(i.updated_at, o.updated_at)           as source_updated_at
from {{ ref('stg_order_items') }} i
join {{ ref('stg_orders') }} o        on o.order_id = i.order_id
left join {{ ref('stg_products') }} p on p.product_id = i.product_id
where i.is_valid_quantity                         -- quantity <= 0 rows are excluded (see data quality report)
{% if is_incremental() %}
  and greatest(i.updated_at, o.updated_at) > (select max(source_updated_at) from {{ this }})
{% endif %}
