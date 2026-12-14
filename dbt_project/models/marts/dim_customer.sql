-- Grain: one row per source customer_id. (SCD Type 1: current values only - see docs/warehouse_erd.md)
select
    {{ surrogate_key('c.customer_id') }} as customer_key,
    c.customer_id,
    c.first_name, c.last_name, c.email, c.phone,
    c.city, c.state,
    coalesce(r.region, 'Unknown')       as region,
    c.country, c.signup_date,
    c.is_duplicate_email
from {{ ref('stg_customers') }} c
left join {{ ref('state_region') }} r on r.state = c.state
