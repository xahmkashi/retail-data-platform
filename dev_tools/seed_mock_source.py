"""DEV ONLY: builds a messy fake copy of the `shop` source schema in a LOCAL Postgres,
so the pipeline can be developed and tested without touching the real source.
NEVER point this at the real source database (it drops and recreates the schema).

Columns match the real source (checked with dev_tools/check_source.py).
Usage:  python dev_tools/seed_mock_source.py
Env:    MOCK_SOURCE_URL (default postgresql+psycopg2://etl:etl@localhost:5432/source_db)
        MOCK_TS_TYPE    (timestamptz [default] or timestamp) - to test both kinds of source
"""
import os
import random
from datetime import datetime, timedelta

from sqlalchemy import create_engine, text

URL = os.getenv("MOCK_SOURCE_URL", "postgresql+psycopg2://etl:etl@localhost:5432/source_db")
TS = os.getenv("MOCK_TS_TYPE", "timestamptz")
random.seed(42)

DDL = f"""
drop schema if exists shop cascade;
create schema shop;
create table shop.categories (category_id int primary key, category_name text, description text,
  created_at {TS} not null, updated_at {TS} not null);
create table shop.customers (customer_id int primary key, first_name text, last_name text, email text, phone text,
  signup_date date, is_active boolean, created_at {TS} not null, updated_at {TS} not null);
create table shop.addresses (address_id int primary key, customer_id int references shop.customers, address_type text,
  address_line text, city text, state text, country text, postal_code text, is_default boolean,
  created_at {TS} not null, updated_at {TS} not null);
create table shop.products (product_id int primary key, category_id int references shop.categories, sku text,
  product_name text, unit_price numeric(10,2), cost_price numeric(10,2), is_active boolean,
  created_at {TS} not null, updated_at {TS} not null);
create table shop.orders (order_id int primary key, customer_id int references shop.customers,
  shipping_address_id int references shop.addresses, order_date {TS}, status text, total_amount numeric(12,2),
  created_at {TS} not null, updated_at {TS} not null);
create table shop.order_items (order_item_id int primary key, order_id int references shop.orders,
  product_id int references shop.products, quantity int, unit_price numeric(10,2), discount_pct numeric(5,2),
  created_at {TS} not null, updated_at {TS} not null);
create table shop.payments (payment_id int primary key, order_id int references shop.orders, payment_method text,
  payment_status text, amount numeric(12,2), transaction_ref text, paid_at {TS},
  created_at {TS} not null, updated_at {TS} not null);
"""

CATEGORIES = ["Electronics", "Home & Kitchen", "Books", "Clothing", "Sports"]
CITIES = [("New York", "NY"), ("Los Angeles", "CA"), ("Chicago", "IL"), ("Houston", "TX"),
          ("Seattle", "WA"), ("Miami", "FL"), ("Denver", "CO"), ("Boston", "MA")]
FIRST = ["Ada", "Tunde", "Maria", "John", "Chen", "Aisha", "Liam", "Sofia", "Kofi", "Emma"]
LAST = ["Smith", "Okafor", "Garcia", "Brown", "Wang", "Bello", "Jones", "Silva", "Mensah", "Davis"]
STATUSES = ["pending", "paid", "shipped", "delivered", "cancelled", "refunded"]
METHODS = ["credit_card", "paypal", "bank_transfer"]


def messy(value):
    """Randomly make text inconsistent (case, spaces)."""
    r = random.random()
    if r < 0.15:
        return value.upper()
    if r < 0.25:
        return value.lower()
    if r < 0.32:
        return f" {value} "
    return value


def seed():
    eng = create_engine(URL)
    start = datetime(2025, 1, 1)
    with eng.begin() as c:
        c.execute(text(DDL))
        for i, n in enumerate(CATEGORIES, 1):
            c.execute(text("insert into shop.categories values (:i,:n,'desc',:t,:t)"), dict(i=i, n=n, t=start))

        emails = []
        for cid in range(1, 301):
            fn, ln = random.choice(FIRST), random.choice(LAST)
            email = f"{fn}.{ln}{cid}@Example.com"
            if cid > 290:                       # duplicates of earlier customers
                email = emails[cid - 291]
            emails.append(email)
            if random.random() < 0.05:
                email = None
            signup = start + timedelta(days=random.randint(0, 600))
            c.execute(text("insert into shop.customers values (:i,:fn,:ln,:em,:ph,:sd,true,:t,:t)"),
                      dict(i=cid, fn=messy(fn), ln=ln, em=email, ph=None if random.random() < 0.1 else f"555-{cid:04d}",
                           sd=signup.date(), t=signup))
        aid = 1
        shipping_of = {}
        for cid in range(1, 301):
            for typ, default in (("billing", True), ("shipping", True)):
                city, st = random.choice(CITIES)
                c.execute(text("insert into shop.addresses values (:a,:c,:ty,:s,:city,:st,'US',:z,:d,:t,:t)"),
                          dict(a=aid, c=cid, ty=typ, s=f"{random.randint(1,999)} Main St", city=messy(city),
                               st=messy(st), z=f"{random.randint(10000,99999)}", d=default, t=start))
                if typ == "shipping":
                    shipping_of[cid] = aid
                aid += 1

        prods = []
        for pid in range(1, 61):
            price = round(random.uniform(5, 400), 2)
            cost = round(price * random.uniform(0.4, 0.8), 2)
            if pid in (7, 19):
                price = 0
            if pid == 33:
                cost = round(price * 1.3, 2)
            prods.append((pid, price))
            c.execute(text("insert into shop.products values (:i,:c,:sku,:n,:p,:co,true,:t,:t)"),
                      dict(i=pid, c=random.randint(1, 5), sku=f"SKU-{pid:04d}", n=messy(f"Product {pid}"), p=price,
                           co=cost, t=start))

        oid = iid = pay_id = 1
        for _ in range(3000):
            cust = random.randint(1, 300)
            od = start + timedelta(days=random.randint(30, 700), seconds=random.randint(0, 86000))
            status = messy(random.choices(STATUSES, [5, 15, 15, 50, 10, 5])[0])
            c.execute(text("insert into shop.orders values (:o,:c,:a,:d,:s,null,:d,:u)"),
                      dict(o=oid, c=cust, a=shipping_of[cust], s=status, d=od,
                           u=od + timedelta(days=random.randint(0, 5))))
            total = 0
            for _ in range(random.randint(1, 4)):
                p, price = random.choice(prods)
                qty = random.choices([1, 2, 3, 5, 0, -1], [50, 25, 12, 8, 3, 2])[0]
                up = None if random.random() < 0.02 else price
                disc = random.choice([0, 0, 0, 5, 10, 20])
                total += (up or price) * max(qty, 0) * (1 - disc / 100)
                c.execute(text("insert into shop.order_items values (:i,:o,:p,:q,:up,:di,:t,:t)"),
                          dict(i=iid, o=oid, p=p, q=qty, up=up, di=disc, t=od))
                iid += 1
            c.execute(text("update shop.orders set total_amount=:t where order_id=:o"), dict(t=round(total, 2), o=oid))
            for _ in range(random.choices([1, 2], [85, 15])[0]):
                m = random.choice(METHODS)
                m = random.choice([m, m, m.upper(), m.replace("_", " ").title()])
                pst = random.choices(["success", "failed", "pending", "SUCCESS"], [70, 15, 8, 7])[0]
                amt = round(total, 2) if random.random() > 0.01 else -round(total, 2)
                c.execute(text("insert into shop.payments values (:p,:o,:m,:s,:a,:ref,:d,:d,:d)"),
                          dict(p=pay_id, o=oid, m=m, s=pst, a=amt, ref=f"TX{pay_id:07d}", d=od + timedelta(minutes=5)))
                pay_id += 1
            oid += 1
    print(f"Mock source seeded ({TS}): 300 customers, 60 products, 3000 orders.")


if __name__ == "__main__":
    seed()
