"""DEV ONLY: builds a messy fake copy of the `shop` source schema in a LOCAL Postgres,
so the pipeline can be developed and tested without touching the real Supabase source.

NEVER point this at the real source database (it drops and recreates the schema).
Column names are my best guess of the real ERD - compare with the ERD in the course
guide and adjust sql/warehouse_ddl.sql + dbt models if they differ.

Usage:  python dev_tools/seed_mock_source.py
Env:    MOCK_SOURCE_URL (default postgresql+psycopg2://etl:etl@localhost:5432/source_db)
"""
import os
import random
from datetime import datetime, timedelta

from sqlalchemy import create_engine, text

URL = os.getenv("MOCK_SOURCE_URL", "postgresql+psycopg2://etl:etl@localhost:5432/source_db")
random.seed(42)

DDL = """
drop schema if exists shop cascade;
create schema shop;
create table shop.categories (category_id int primary key, name text, created_at timestamp, updated_at timestamp);
create table shop.customers (customer_id int primary key, first_name text, last_name text, email text, phone text,
  city text, state text, country text, signup_date date, created_at timestamp, updated_at timestamp);
create table shop.addresses (address_id int primary key, customer_id int references shop.customers, address_type text,
  street text, city text, state text, postal_code text, created_at timestamp, updated_at timestamp);
create table shop.products (product_id int primary key, category_id int references shop.categories, name text,
  price numeric(10,2), cost numeric(10,2), created_at timestamp, updated_at timestamp);
create table shop.orders (order_id int primary key, customer_id int references shop.customers, status text,
  total_amount numeric(12,2), order_date timestamp, created_at timestamp, updated_at timestamp);
create table shop.order_items (order_item_id int primary key, order_id int references shop.orders,
  product_id int references shop.products, quantity int, unit_price numeric(10,2), discount numeric(4,2),
  created_at timestamp, updated_at timestamp);
create table shop.payments (payment_id int primary key, order_id int references shop.orders, method text,
  status text, amount numeric(12,2), paid_at timestamp, created_at timestamp, updated_at timestamp);
"""

CATEGORIES = ["Electronics", "Home & Kitchen", "Books", "Clothing", "Sports"]
CITIES = [("New York", "NY"), ("Los Angeles", "CA"), ("Chicago", "IL"), ("Houston", "TX"),
          ("Seattle", "WA"), ("Miami", "FL"), ("Denver", "CO"), ("Boston", "MA")]
FIRST = ["Ada", "Tunde", "Maria", "John", "Chen", "Aisha", "Liam", "Sofia", "Kofi", "Emma"]
LAST = ["Smith", "Okafor", "Garcia", "Brown", "Wang", "Bello", "Jones", "Silva", "Mensah", "Davis"]
STATUSES = ["pending", "paid", "shipped", "delivered", "cancelled", "refunded"]
METHODS = ["credit_card", "paypal", "bank_transfer"]


def messy(value, kind):
    """Randomly make text inconsistent (case, spaces, abbreviations)."""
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
            c.execute(text("insert into shop.categories values (:i,:n,:t,:t)"), dict(i=i, n=n, t=start))

        # customers (with some duplicate emails, null emails/phones, messy text)
        custs = []
        for cid in range(1, 301):
            fn, ln = random.choice(FIRST), random.choice(LAST)
            city, st = random.choice(CITIES)
            email = f"{fn}.{ln}{cid}@Example.com"
            if cid > 290:   # duplicates of earlier customers
                email = custs[cid - 291]["email"]
            if random.random() < 0.05:
                email = None
            signup = start + timedelta(days=random.randint(0, 600))
            row = dict(i=cid, fn=messy(fn, 0), ln=ln, em=email, ph=None if random.random() < 0.1 else f"555-{cid:04d}",
                       city=messy(city, 0), st=messy(st, 0), co="US", sd=signup.date(), t=signup)
            custs.append({"email": email, "signup": signup})
            c.execute(text("""insert into shop.customers values (:i,:fn,:ln,:em,:ph,:city,:st,:co,:sd,:t,:t)"""), row)
        aid = 1
        for cid in range(1, 301):
            for typ in ("billing", "shipping"):
                city, st = random.choice(CITIES)
                c.execute(text("insert into shop.addresses values (:a,:c,:ty,:s,:city,:st,:z,:t,:t)"),
                          dict(a=aid, c=cid, ty=typ, s=f"{random.randint(1,999)} Main St", city=messy(city, 0),
                               st=st, z=f"{random.randint(10000,99999)}", t=start))
                aid += 1

        # products
        prods = []
        for pid in range(1, 61):
            price = round(random.uniform(5, 400), 2)
            cost = round(price * random.uniform(0.4, 0.8), 2)
            if pid in (7, 19):
                price = 0            # invalid price
            if pid == 33:
                cost = round(price * 1.3, 2)  # cost > price
            prods.append((pid, price))
            c.execute(text("insert into shop.products values (:i,:c,:n,:p,:co,:t,:t)"),
                      dict(i=pid, c=random.randint(1, 5), n=messy(f"Product {pid}", 0), p=price, co=cost, t=start))

        # orders / items / payments
        oid = iid = pid_pay = 1
        for _ in range(3000):
            cust = random.randint(1, 300)
            od = start + timedelta(days=random.randint(30, 700), seconds=random.randint(0, 86000))
            status = messy(random.choices(STATUSES, [5, 15, 15, 50, 10, 5])[0], 1)
            c.execute(text("insert into shop.orders values (:o,:c,:s,:tot,:d,:d,:u)"),
                      dict(o=oid, c=cust, s=status, tot=None, d=od, u=od + timedelta(days=random.randint(0, 5))))
            total = 0
            for _ in range(random.randint(1, 4)):
                p, price = random.choice(prods)
                qty = random.choices([1, 2, 3, 5, 0, -1], [50, 25, 12, 8, 3, 2])[0]
                up = None if random.random() < 0.02 else price
                disc = random.choice([0, 0, 0, 0.05, 0.1, 0.2])
                total += (up or price) * max(qty, 0) * (1 - disc)
                c.execute(text("insert into shop.order_items values (:i,:o,:p,:q,:up,:di,:t,:t)"),
                          dict(i=iid, o=oid, p=p, q=qty, up=up, di=disc, t=od))
                iid += 1
            c.execute(text("update shop.orders set total_amount=:t where order_id=:o"), dict(t=round(total, 2), o=oid))
            for _ in range(random.choices([1, 2], [85, 15])[0]):
                m = random.choice(METHODS)
                m = random.choice([m, m, m.upper(), m.replace("_", " ").title(), "cc" if m == "credit_card" else m])
                pst = random.choices(["success", "failed", "pending", "SUCCESS"], [70, 15, 8, 7])[0]
                amt = round(total, 2) if random.random() > 0.01 else -round(total, 2)
                c.execute(text("insert into shop.payments values (:p,:o,:m,:s,:a,:d,:d,:d)"),
                          dict(p=pid_pay, o=oid, m=m, s=pst, a=amt, d=od + timedelta(minutes=5)))
                pid_pay += 1
            oid += 1
    print("Mock source seeded: 300 customers, 60 products, 3000 orders.")


if __name__ == "__main__":
    seed()
