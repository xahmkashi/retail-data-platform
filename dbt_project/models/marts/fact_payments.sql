-- GRAIN: one row per payment attempt (a single order can have several attempts).
select
    pay.payment_id,
    pay.order_id,
    {{ surrogate_key('o.customer_id') }}           as customer_key,
    cast(to_char(pay.paid_at, 'YYYYMMDD') as int)  as date_key,
    pay.method                                     as payment_method,
    pay.status                                     as payment_status,
    (pay.status = 'successful')                       as is_successful,
    pay.amount
from {{ ref('stg_payments') }} pay
join {{ ref('stg_orders') }} o on o.order_id = pay.order_id
where pay.is_valid_amount
