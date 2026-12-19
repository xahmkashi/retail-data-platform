import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import db
from sqlalchemy import text

CHECKS = [
    ("customers total", "select count(*) from staging.customers"),
    ("customers missing email", "select count(*) from staging.customers where email is null or trim(email) = ''"),
    ("customers missing phone", "select count(*) from staging.customers where phone is null or trim(phone) = ''"),
    ("customers sharing an email with an earlier customer", "select count(*) from analytics_stg.stg_customers where is_duplicate_email"),
    ("customers with no address", "select count(*) from staging.customers c where not exists (select 1 from staging.addresses a where a.customer_id = c.customer_id)"),
    ("addresses: city needs cleaning (case/spaces)", "select count(*) from staging.addresses where city is not null and city <> initcap(trim(city))"),
    ("addresses: state needs cleaning", "select count(*) from staging.addresses where state is not null and state <> upper(trim(state))"),
    ("orders total", "select count(*) from staging.orders"),
    ("orders with status 'complete'", "select count(*) from staging.orders where lower(trim(status)) = 'complete'"),
    ("orders: status needs cleaning (case/spaces)", "select count(*) from staging.orders where status <> lower(trim(status))"),
    ("orders missing total_amount", "select count(*) from staging.orders where total_amount is null"),
    ("orders missing shipping_address_id", "select count(*) from staging.orders where shipping_address_id is null"),
    ("orders where total differs from sum of lines by more than 1 (may include fees)", "select count(*) from staging.orders o join (select order_id, sum(quantity * coalesce(unit_price,0) * (1 - coalesce(discount_pct,0)/100.0)) s from staging.order_items where quantity > 0 group by 1) l using (order_id) where abs(o.total_amount - l.s) > 1"),
    ("products with unit_price <= 0", "select count(*) from staging.products where unit_price <= 0"),
    ("products with cost_price > unit_price", "select count(*) from staging.products where cost_price > unit_price"),
    ("order_items with quantity <= 0", "select count(*) from staging.order_items where quantity <= 0"),
    ("order_items missing unit_price", "select count(*) from staging.order_items where unit_price is null"),
    ("order_items discount_pct min / max", "select min(discount_pct) || ' / ' || max(discount_pct) from staging.order_items"),
    ("order_items rows not in fact_order_items", "select (select count(*) from staging.order_items) - (select count(*) from analytics.fact_order_items)"),
    ("payments with amount <= 0", "select count(*) from staging.payments where amount <= 0"),
    ("payments with status refunded", "select count(*) from staging.payments where lower(trim(payment_status)) = 'refunded'"),
    ("payments: method needs cleaning (case/spaces)", "select count(*) from staging.payments where payment_method <> lower(trim(payment_method))"),
]

engine = db.warehouse_engine()
for label, sql in CHECKS:
    try:
        with engine.connect() as conn:
            print(f"{label}: {conn.execute(text(sql)).scalar()}")
    except Exception as exc:
        print(f"{label}: ERROR {str(exc).splitlines()[0]}")
engine.dispose()
