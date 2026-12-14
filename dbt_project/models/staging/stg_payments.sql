with cleaned as (
    select
        payment_id, order_id,
        replace(lower(trim(method)), ' ', '_') as method_raw,
        lower(trim(status))                    as status,
        amount, paid_at, updated_at
    from {{ source('staging', 'payments') }}
)
select
    payment_id, order_id,
    case method_raw when 'cc' then 'credit_card' else method_raw end as method,
    status, amount, (amount > 0) as is_valid_amount, paid_at, updated_at
from cleaned
