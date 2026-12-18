-- Day 1 exploration: run these against the SOURCE (shop schema) and record findings in docs/data_quality.md
-- (psql, DBeaver or the Supabase SQL editor all work; these only READ).
select 'customers' t, count(*) from shop.customers union all
select 'addresses', count(*) from shop.addresses union all
select 'products', count(*) from shop.products union all
select 'orders', count(*) from shop.orders union all
select 'order_items', count(*) from shop.order_items union all
select 'payments', count(*) from shop.payments;

-- missing values
select count(*) filter (where email is null or trim(email) = '') missing_email,
       count(*) filter (where phone is null or trim(phone) = '') missing_phone from shop.customers;
-- duplicate customers (same email ignoring case/spaces)
select lower(trim(email)) e, count(*) from shop.customers group by 1 having count(*) > 1;

-- inconsistent text: look at the DISTINCT values (these drive the accepted_values tests + revenue_statuses var)
select status, count(*) from shop.orders group by 1 order by 2 desc;
select payment_method, count(*) from shop.payments group by 1 order by 2 desc;
select payment_status, count(*) from shop.payments group by 1 order by 2 desc;
select address_type, count(*) from shop.addresses group by 1 order by 2 desc;
select state, count(*) from shop.addresses group by 1 order by 1;      -- codes or full names? (drives the state_region seed)
select city, count(*) from shop.addresses group by 1 order by 1;

-- invalid numbers
select count(*) as bad_prices from shop.products where unit_price <= 0 or cost_price > unit_price;
select count(*) as bad_quantity from shop.order_items where quantity <= 0;
select count(*) as missing_unit_price from shop.order_items where unit_price is null;
select min(discount_pct), max(discount_pct) from shop.order_items;       -- 0-100 or 0-1 ? (dbt assumes 0-100)
select count(*) as negative_amount from shop.payments where amount < 0;
select count(*) as missing_total from shop.orders where total_amount is null;
-- customers with no address / orders with no shipping address
select count(*) from shop.customers c where not exists (select 1 from shop.addresses a where a.customer_id = c.customer_id);
select count(*) from shop.orders where shipping_address_id is null;
