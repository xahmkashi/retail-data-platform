-- Day 1 exploration: run these against the SOURCE (shop schema) and record findings in docs/data_quality.md
select 'customers' t, count(*) from shop.customers union all
select 'addresses', count(*) from shop.addresses union all
select 'products', count(*) from shop.products union all
select 'orders', count(*) from shop.orders union all
select 'order_items', count(*) from shop.order_items union all
select 'payments', count(*) from shop.payments;
-- null checks
select count(*) filter (where email is null) null_email, count(*) filter (where phone is null) null_phone from shop.customers;
-- duplicate emails (case/space-insensitive)
select lower(trim(email)) e, count(*) from shop.customers group by 1 having count(*) > 1;
-- inconsistent text
select status, count(*) from shop.orders group by 1 order by 2 desc;
select method, count(*) from shop.payments group by 1 order by 2 desc;
select status, count(*) from shop.payments group by 1 order by 2 desc;
select city, count(*) from shop.customers group by 1 order by 1;
-- invalid numbers
select count(*) from shop.products where price <= 0 or cost > price;
select count(*) from shop.order_items where quantity <= 0;
select count(*) from shop.order_items where unit_price is null;
select count(*) from shop.payments where amount < 0;
-- does order total match its lines?
select count(*) from shop.orders o where total_amount is null;
