-- Static warehouse DDL (schemas + pipeline bookkeeping). Safe to re-run.
-- The staging.* tables are generated from the source's column names/types by `python src/main.py --init`
-- (see src/main.py create_staging_tables) and a copy of the result is saved in sql/staging_tables_generated.sql.
create schema if not exists staging;       -- raw copies of source tables
create schema if not exists etl;           -- pipeline bookkeeping
create schema if not exists analytics_stg; -- dbt staging views (cleaned)
create schema if not exists analytics;     -- dbt marts (star schema)

-- one watermark per table = highest updated_at successfully loaded.
-- Stored as TEXT (ISO timestamp) so it round-trips exactly whatever type the source uses.
create table if not exists etl.watermark (
  table_name text primary key, last_updated_at text, last_run_at timestamptz default now());

-- one row per table per pipeline run (the "record of every run")
create table if not exists etl.pipeline_run_log (
  run_id text, table_name text, load_type text, started_at timestamptz, finished_at timestamptz,
  rows_read int, rows_loaded int, status text, error_message text);
