-- Cleans text and FLAGS (not deletes) customers sharing an email with an earlier customer.
with cleaned as (
    select
        customer_id,
        initcap(trim(first_name))            as first_name,
        initcap(trim(last_name))             as last_name,
        nullif(lower(trim(email)), '')       as email,
        nullif(trim(phone), '')              as phone,
        signup_date,
        is_active,
        updated_at
    from {{ source('staging', 'customers') }}
)
select
    *,
    (email is not null
     and row_number() over (partition by email order by customer_id) > 1) as is_duplicate_email
from cleaned
