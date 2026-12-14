# Data Quality Report

> **Replace the "found" column with YOUR findings.** Run `sql/profile_source.sql` on the real source and record
> real counts. The rows below are the problem *types* the capstone brief warns about and where each is handled
> in this repo; the numbers must come from the real data.

| # | Table | Problem type | How to find it | Found (fill in) | How I handled it |
|---|-------|--------------|----------------|-----------------|------------------|
| 1 | customers | Duplicate customers (same email, different id) | group by lower(trim(email)) having count(*)>1 | | Kept all rows (orders reference the ids); flagged `is_duplicate_email` in `stg_customers` / `dim_customer` |
| 2 | customers | Missing email / phone | count(*) filter (where email is null) | | `nullif(trim(...), '')` so blanks and nulls look the same; kept the rows |
| 3 | customers, addresses | Inconsistent city/state text (case, spaces) | select distinct city | | `initcap(trim(city))`, `upper(trim(state))` in staging models |
| 4 | orders | Inconsistent status text ("Delivered ", "SHIPPED") | group by status | | `lower(trim(status))` + `accepted_values` test |
| 5 | payments | Inconsistent method/status spelling | group by method | | Normalised in `stg_payments` (lowercase, underscores, `cc` -> `credit_card`) + `accepted_values` tests |
| 6 | products | Price <= 0, or cost > price | where price <= 0 or cost > price | | Kept, flagged `has_valid_pricing` |
| 7 | order_items | Quantity <= 0 | where quantity <= 0 | | Excluded from `fact_order_items` (`is_valid_quantity`) |
| 8 | order_items | Missing unit_price | where unit_price is null | | Filled from the product's current price (an assumption: history of price is not known) |
| 9 | payments | Negative amounts | where amount < 0 | | Excluded from `fact_payments` (`is_valid_amount`) |
| 10 | orders | `total_amount` null or not equal to sum of its lines | compare to sum(line) | | Revenue is calculated from lines, never from `orders.total_amount` |

## Known limitations
- Rows deleted in the source are not detected (cursor-based `updated_at` sync only sees inserts/updates).
- Rows excluded from facts are not lost: they remain in `staging.*` and the `stg_*` views.
