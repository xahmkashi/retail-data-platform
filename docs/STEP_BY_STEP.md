# Build it step by step (beginner guide)

Follow in order. After each step, run the check and make a git commit with a message describing what YOU did.
Aim for 15+ commits in total. Try to type/understand each file rather than just copying it.

## Day 1 - Setup and explore
1. `python -m venv .venv`, activate it, `pip install -r requirements.txt`.
2. Copy `.env.example` to `.env`; fill in the source (instructor) and warehouse (local Postgres) values.
3. Create the warehouse DB: `createdb retail_dw`.
4. Test the source: run `select count(*) from shop.customers;` from Python (`src/db.py` `check_connection` does a `select 1`).
5. Run every query in `sql/profile_source.sql` on the source. Write down what is wrong (nulls, duplicates, odd text).
   Run `python dev_tools/check_source.py` to see every real table, column and type.
   Commit: "Explore source data".

## Day 2 - Design the model
6. Decide the grain (one row per order line item). Write it in `docs/warehouse_erd.md`.
7. Pick the star: `fact_order_items`, `dim_customer`, `dim_product`, `dim_date` (+ `fact_payments`). Draw the Mermaid ERD.
8. Read `sql/warehouse_ddl.sql` (schemas + `etl.*` run log/watermark). Staging tables are generated from the source's columns by `--init`; the result is saved in `sql/staging_tables_generated.sql`.

## Day 3 - Full load
9. `python src/main.py --init` creates schemas and tables.
10. `python src/main.py` - check counts match: `select count(*) from staging.orders;` vs the source.

## Day 4 - Incremental load, logs, retries
11. Run `python src/main.py` again. Look at `logs/pipeline.log` and `select * from etl.pipeline_run_log;`.
12. Prove no duplicates: `select count(*), count(distinct order_id) from staging.orders;`
13. Prove it is incremental: wait for source changes (or use `dev_tools` on a local fake source) and re-run;
    only a few rows should move.
14. Break it on purpose (wrong password; rename a staging column), read the log, fix it, re-run.
    Paste real log lines into `docs/failure_and_recovery.md`.

## Day 5 - Check-in with instructor. Show: log, run table, ERD.

## Days 6-8 - dbt (run from `dbt_project/` after `set -a; source ../.env; set +a`)
15. `dbt debug --profiles-dir .` (connection check).
16. `sources.yml` then `stg_*` models: `dbt run --select staging --profiles-dir .`
17. `dbt seed`, then dimensions, then facts: `dbt run`.
18. Add tests in the `schema.yml` files; `dbt test`. Fix failures by understanding them (data problem or model bug?).
19. Run a second time after new source data and confirm `fact_order_items` only processes changed rows.
20. `dbt docs generate` + `dbt docs serve`, screenshot the lineage graph into `docs/`.

## Day 9 - Analysis and data quality
21. Run `sql/analysis_queries.sql`; write one-line interpretations from YOUR results.
22. Fill in the "Found" column of `docs/data_quality.md` using real counts.

## Day 10 - Polish
23. Fresh-clone test: clone into a new folder, follow only the README. Fix anything that breaks.
24. Record the 5-10 minute demo: architecture -> run pipeline -> failure/recovery -> dbt run/test -> analysis.

## Things to be able to explain in the demo
- Why `updated_at >= watermark` and not `>`; why the watermark is saved in the same transaction as the data.
- Why `ON CONFLICT` makes re-runs safe.
- Why the fact grain is the line item and what SCD Type 1 means for customer city / product price.
