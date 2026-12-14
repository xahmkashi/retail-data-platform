-- Cleans text, standardises case, and FLAGS (not deletes) customers sharing an email with an earlier customer.
with src as (
    select * from {{ source('staging', 'customers') }}
),
cleaned as (
    select
        customer_id,
        initcap(trim(first_name))            as first_name,
        initcap(trim(last_name))             as last_name,
        nullif(lower(trim(email)), '')       as email,
        nullif(trim(phone), '')              as phone,
        initcap(trim(city))                  as city,
        upper(trim(state))                   as state,
        upper(trim(country))                 as country,
        signup_date,
        updated_at
    from src
)
select
    *,
    case when email is not null
              and row_number() over (partition by email order by customer_id) > 1
         then true else false end            as is_duplicate_email
from cleaned
