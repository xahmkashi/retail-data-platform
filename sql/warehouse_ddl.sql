-- Warehouse DDL. Run once (src/main.py --init does it for you). Safe to re-run.
create schema if not exists staging;      -- raw copies of source tables
create schema if not exists etl;          -- pipeline bookkeeping
create schema if not exists analytics_stg;-- dbt staging views (cleaned)
create schema if not exists analytics;    -- dbt marts (star schema)

-- ---------- staging: raw copies (+ _loaded_at) ----------
create table if not exists staging.categories (
  category_id int primary key, name text, created_at timestamp, updated_at timestamp,
  _loaded_at timestamptz default now());
create table if not exists staging.customers (
  customer_id int primary key, first_name text, last_name text, email text, phone text, city text, state text,
  country text, signup_date date, created_at timestamp, updated_at timestamp, _loaded_at timestamptz default now());
create table if not exists staging.addresses (
  address_id int primary key, customer_id int, address_type text, street text, city text, state text,
  postal_code text, created_at timestamp, updated_at timestamp, _loaded_at timestamptz default now());
create table if not exists staging.products (
  product_id int primary key, category_id int, name text, price numeric(10,2), cost numeric(10,2),
  created_at timestamp, updated_at timestamp, _loaded_at timestamptz default now());
create table if not exists staging.orders (
  order_id int primary key, customer_id int, status text, total_amount numeric(12,2), order_date timestamp,
  created_at timestamp, updated_at timestamp, _loaded_at timestamptz default now());
create table if not exists staging.order_items (
  order_item_id int primary key, order_id int, product_id int, quantity int, unit_price numeric(10,2),
  discount numeric(4,2), created_at timestamp, updated_at timestamp, _loaded_at timestamptz default now());
create table if not exists staging.payments (
  payment_id int primary key, order_id int, method text, status text, amount numeric(12,2), paid_at timestamp,
  created_at timestamp, updated_at timestamp, _loaded_at timestamptz default now());

-- ---------- etl bookkeeping ----------
-- one watermark per table = the highest updated_at we have successfully loaded
create table if not exists etl.watermark (
  table_name text primary key, last_updated_at timestamp, last_run_at timestamptz default now());
-- one row per table per pipeline run (the "record of every run")
create table if not exists etl.pipeline_run_log (
  run_id text, table_name text, load_type text, started_at timestamptz, finished_at timestamptz,
  rows_read int, rows_loaded int, status text, error_message text);
