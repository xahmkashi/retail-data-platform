# Data Quality Report

Counts come from `dev_tools/profile_counts.py` and `sql/profile_source.sql` run on the loaded data (1,500 orders, 3,651 order items, 1,583 payments, 310 customers, 465 addresses).

## Problems found and how I handled them

| # | Table | Problem | Found | How I handled it |
|---|-------|---------|-------|------------------|
| 1 | customers | Customers sharing an email with an earlier customer | 10 | Kept all rows (orders reference the ids) and flagged `is_duplicate_email` in `stg_customers` and `dim_customer` |
| 2 | customers | Missing email / missing phone | 15 / 12 | Blanks and nulls both become NULL (`nullif(trim(...), '')`); rows kept |
| 3 | orders | Inconsistent status text (case/spaces) | 137 of 1,500 | `lower(trim(status))` in `stg_orders` |
| 4 | orders | Same status under two spellings: `complete` vs `completed` | 68 rows use `complete` | Merged into `completed` in `stg_orders` |
| 5 | addresses | State text differs from the upper-case form used for joins (title case, e.g. "Oyo") | 408 of 465 | `upper(trim(state))` in `stg_addresses`; only a capitalisation difference, no wrong values |
| 6 | order_items | Quantity of zero or less | 5 | Excluded from `fact_order_items` (flag `is_valid_quantity`); they remain in staging |
| 7 | orders | `total_amount` differs from the sum of its lines by more than 1 | 9 | Revenue is calculated from the line items, never from `orders.total_amount`. Cause not investigated (fees or rounding are possible) |
| 8 | payments / orders | Real category values differed from my first assumptions | method: card, bank_transfer, ussd, pay_on_delivery, wallet; payment status: successful (1,222), failed (217), pending (85), refunded (59) | Updated the `accepted_values` tests and the `is_successful` rule |
| 9 | all | January and December 2026 are partial months | December has only 6 orders | Excluded from trend interpretation (see Q1 in `sql/analysis_queries.sql`) |
| 10 | dim_customer | Region lookup seed assumed US state codes, but the data uses Nigerian states | all 310 customers had region `Unknown` | Replaced `seeds/state_region.csv` with Nigeria's 36 states and FCT mapped to the 6 geopolitical zones; region now populated |

## Decisions
- **Revenue** counts orders with status `completed` or `shipped` (`revenue_statuses` in `dbt_project/dbt_project.yml`). `pending`, `processing`, `cancelled` and `refunded` are excluded. I left `processing` out because it is unclear whether payment has been taken.
- **Refunded payments (59)** count as not successful in the payment success rate.
- **Discounts**: `discount_pct` ranges from 0 to 15, consistent with a 0 to 100 percentage; a dbt test enforces the range.

## Checked and found clean
No missing `total_amount`, `unit_price` or `shipping_address_id`; no products with price of zero or cost above price; no payments with zero or negative amounts; no customers without an address; city text already clean. The safeguards for these cases stay in the models in case future data contains them.

## Known limitations
- Rows deleted in the source are not detected (cursor-based `updated_at` sync sees only inserts and updates).
- Rows excluded from the facts are not lost: they remain in `staging.*` and the `stg_*` views.