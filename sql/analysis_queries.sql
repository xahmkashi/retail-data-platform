-- Run against the warehouse:  psql -d retail_dw -f sql/analysis_queries.sql
-- "Revenue" = lines from orders with status paid / shipped / delivered (fact_order_items.is_revenue_order).
-- INTERPRETATION lines below: rewrite them from YOUR results on the real data.

-- Q1. Monthly revenue and change vs previous month (CTE + LAG)
with monthly as (
    select d.year_month, sum(f.line_revenue) as revenue
    from analytics.fact_order_items f
    join analytics.dim_date d on d.date_key = f.date_key
    where f.is_revenue_order
    group by d.year_month
)
select year_month, revenue,
       lag(revenue) over (order by year_month) as prev_month_revenue,
       round(100.0 * (revenue - lag(revenue) over (order by year_month))
             / nullif(lag(revenue) over (order by year_month), 0), 1) as pct_change
from monthly
order by year_month;
-- Interpretation: <what does the trend show? any month with a big jump or drop?>

-- Q2. Top 5 products by revenue within each category (window ranking)
with product_rev as (
    select p.category_name, p.product_name, sum(f.line_revenue) as revenue
    from analytics.fact_order_items f
    join analytics.dim_product p on p.product_key = f.product_key
    where f.is_revenue_order
    group by p.category_name, p.product_name
),
ranked as (
    select *, dense_rank() over (partition by category_name order by revenue desc) as rnk
    from product_rev
)
select category_name, rnk, product_name, revenue
from ranked where rnk <= 5
order by category_name, rnk;
-- Interpretation: <are a few products driving most revenue in each category?>

-- Q3. Customer lifetime value and tier (NTILE: top third Gold, middle Silver, bottom Bronze)
with ltv as (
    select c.customer_key, c.customer_id, sum(f.line_revenue) as lifetime_value
    from analytics.fact_order_items f
    join analytics.dim_customer c on c.customer_key = f.customer_key
    where f.is_revenue_order
    group by c.customer_key, c.customer_id
)
select customer_id, lifetime_value,
       case ntile(3) over (order by lifetime_value desc)
            when 1 then 'Gold' when 2 then 'Silver' else 'Bronze' end as tier
from ltv
order by lifetime_value desc;
-- Interpretation: <how much of total revenue comes from Gold customers?>

-- Q4. Payment success rate by payment method
select payment_method,
       count(*)                                         as attempts,
       count(*) filter (where is_successful)            as successes,
       round(100.0 * count(*) filter (where is_successful) / count(*), 1) as success_rate_pct
from analytics.fact_payments
group by payment_method
order by success_rate_pct desc;
-- Interpretation: <which method fails most?>

-- Q5. New vs returning customers per month
-- "New" = the month of a customer's first revenue order; "returning" = ordered in an earlier month too.
with orders_by_month as (
    select distinct f.customer_key, d.year_month
    from analytics.fact_order_items f
    join analytics.dim_date d on d.date_key = f.date_key
    where f.is_revenue_order
),
first_month as (
    select customer_key, min(year_month) as first_ym from orders_by_month group by customer_key
)
select o.year_month,
       count(*) filter (where o.year_month = fm.first_ym) as new_customers,
       count(*) filter (where o.year_month > fm.first_ym) as returning_customers
from orders_by_month o
join first_month fm using (customer_key)
group by o.year_month
order by o.year_month;
-- Interpretation: <is growth driven by new or returning customers?>
