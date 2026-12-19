# Retail Data Platform

A small ELT pipeline for an online retailer: **extract** from a read-only PostgreSQL source (`shop` schema),
**load** into a warehouse staging schema, **transform** with dbt into a star schema, then answer business questions in SQL.

## Architecture
```mermaid
flowchart LR
    S[(Source Postgres<br/>schema: shop<br/>read-only)] -->|Python: chunked reads,<br/>updated_at watermark| ST[(Warehouse<br/>staging.*<br/>raw copies)]
    ST -->|dbt| V[analytics_stg.stg_*<br/>cleaned views]
    V -->|dbt| M[(analytics.*<br/>star schema)]
    M --> A[sql/analysis_queries.sql]
    ST -.-> L[etl.watermark<br/>etl.pipeline_run_log]
```

## Extraction approach: Python (Option 1)
I chose Python because it gives full control over watermarks, retries and logging, and is more Python practice.
- **Full load** (truncate + reload): `categories`, `products` (small lookup tables).
- **Incremental load** (`updated_at >= watermark`): `customers`, `addresses`, `orders`, `order_items`, `payments`.
- `order_items` is read in chunks (`EXTRACT_CHUNK_SIZE`, default 5000) with a server-side cursor.
- Idempotent: `INSERT ... ON CONFLICT DO UPDATE`; re-runs never create duplicates.
- Each table loads in one transaction; the watermark moves only if the load succeeded.
- 3 connection attempts with a growing wait; every run is logged to `logs/pipeline.log` and `etl.pipeline_run_log`.
- See [docs/failure_and_recovery.md](docs/failure_and_recovery.md).

## Warehouse model
![dbt lineage graph](docs/lineage_graph.png)
Grain: `fact_order_items` = one row per order line item; `fact_payments` = one row per payment attempt.
Full notes and the design decision are in [docs/warehouse_erd.md](docs/warehouse_erd.md). Star schema:

```mermaid
erDiagram
    dim_customer ||--o{ fact_order_items : customer_key
    dim_product  ||--o{ fact_order_items : product_key
    dim_date     ||--o{ fact_order_items : date_key
    dim_customer ||--o{ fact_payments    : customer_key
    dim_date     ||--o{ fact_payments    : date_key
```

## Setup
```bash
git clone <your-repo-url> && cd retail-data-platform
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # fill in source + warehouse credentials (never commit .env)
```
You need a running local Postgres with an empty database named in `WAREHOUSE_DB_NAME` (e.g. `createdb retail_dw`).

## How to run
```bash
python src/main.py                    # extract + load (first run creates staging tables from the source's columns)
python src/main.py --full-refresh     # ignore watermarks and reload everything
python src/main.py --tables orders    # one table only

cd dbt_project
set -a; source ../.env; set +a        # make the .env values visible to dbt (Windows: set them manually)
dbt seed --profiles-dir .
dbt run  --profiles-dir .
dbt test --profiles-dir .
dbt docs generate --profiles-dir . && dbt docs serve --profiles-dir .   # lineage graph -> screenshot to docs/

psql -d retail_dw -f ../sql/analysis_queries.sql
pytest                                # unit tests (from the project root)
```

## Developing without the real source (optional)
`dev_tools/check_source.py` prints the real source tables, columns and types. `dev_tools/seed_mock_source.py` builds a messy fake `shop` schema in a LOCAL database and
`dev_tools/simulate_new_data.py` adds new/changed orders, so you can test incremental loads.
Never point these at the real source (the seeder drops the schema).

## Layout
```
src/        config, db (retry), extract, load, logger, main
sql/        warehouse_ddl.sql, staging_tables_generated.sql, profile_source.sql, analysis_queries.sql
dbt_project/ sources, stg_* (views), marts (dims + facts), seed, tests
docs/       ERD, data quality report, failure & recovery
```
