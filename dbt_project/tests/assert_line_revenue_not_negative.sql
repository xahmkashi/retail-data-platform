-- Singular test: returns rows that BREAK the rule (a passing test returns zero rows).
select order_item_id, line_revenue
from {{ ref('fact_order_items') }}
where line_revenue < 0
