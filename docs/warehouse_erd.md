# Warehouse ERD (star schema, `analytics` schema)

```mermaid
erDiagram
    dim_customer ||--o{ fact_order_items : "customer_key"
    dim_product  ||--o{ fact_order_items : "product_key"
    dim_date     ||--o{ fact_order_items : "date_key"
    dim_customer ||--o{ fact_payments    : "customer_key"
    dim_date     ||--o{ fact_payments    : "date_key"

    dim_customer {
        text customer_key PK "md5(customer_id)"
        int customer_id "business key"
        text first_name
        text last_name
        text email
        text city "from default address"
        text state "from default address"
        text region "from state_region seed"
        bool is_active
        bool is_duplicate_email
    }
    dim_product {
        text product_key PK "md5(product_id)"
        int product_id "business key"
        text sku
        text product_name
        text category_name
        numeric list_price
        numeric unit_cost
        bool is_active
        bool has_valid_pricing
    }
    dim_date {
        int date_key PK "YYYYMMDD"
        date full_date
        int year
        int quarter
        int month
        text year_month
        bool is_weekend
    }
    fact_order_items {
        int order_item_id PK
        int order_id "degenerate dimension"
        text customer_key FK
        text product_key FK
        int date_key FK
        text order_status
        bool is_revenue_order
        int quantity
        numeric unit_price
        numeric discount_pct
        numeric line_revenue
        numeric line_cost
        timestamp source_updated_at
    }
    fact_payments {
        int payment_id PK
        int order_id
        text customer_key FK
        int date_key FK
        text payment_method
        text payment_status
        bool is_successful
        numeric amount
    }
```

## Grain
- `fact_order_items`: **one row per order line item** (one product on one order).
- `fact_payments`: **one row per payment attempt** (an order can have several attempts).

## Design decision
I used **order line item** as the grain of the main fact (not order) because revenue by product and category is
a core business question, and that needs product-level detail. Order-level numbers can always be rolled up from
lines, but lines cannot be recovered from order totals.

Other choices:
- Surrogate keys are `md5(business_key)`: stable between runs, so facts can compute them without a join and
  re-running dbt never changes a key.
- Dimensions are **SCD Type 1** (latest value overwrites). Customer city and product price do change over time;
  keeping history (SCD Type 2) is a stretch goal I have not implemented.
- The source `customers` table has no location, so `dim_customer` takes city/state from the customer's default address.
- A separate `fact_payments` exists because payments have a different grain from line items; mixing them would
  double-count amounts.
