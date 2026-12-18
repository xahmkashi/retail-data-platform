-- Grain: one row per source customer_id. SCD Type 1 (current values only).
-- The customers table has no location, so city/state/country come from the customer's DEFAULT address
-- (shipping preferred, then lowest address_id).
with default_address as (
    select customer_id, city, state, country,
           row_number() over (
               partition by customer_id
               order by is_default desc, case when address_type = 'shipping' then 0 else 1 end, address_id
           ) as rn
    from {{ ref('stg_addresses') }}
)
select
    {{ surrogate_key('c.customer_id') }} as customer_key,
    c.customer_id,
    c.first_name, c.last_name, c.email, c.phone,
    a.city, a.state,
    coalesce(r.region, 'Unknown')        as region,
    a.country,
    c.signup_date, c.is_active, c.is_duplicate_email
from {{ ref('stg_customers') }} c
left join default_address a on a.customer_id = c.customer_id and a.rn = 1
left join {{ ref('state_region') }} r on r.state = a.state
