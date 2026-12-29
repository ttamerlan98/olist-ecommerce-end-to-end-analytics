-- 01_schema_and_cleaning.sql
-- Data-quality checks and clean analytical views on the Olist E-Commerce dataset.
-- Note: In Olist, customer_id is unique per order; customer_unique_id identifies the person.

-- 1. Order status distribution
SELECT
    order_status,
    COUNT(*) AS order_count,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM orders), 2) AS share_pct
FROM orders
GROUP BY order_status
ORDER BY order_count DESC;

-- 2. Data quality audit: missing timestamps, payments, reviews, and category mappings
SELECT 'orders_missing_approved_at' AS check_name, COUNT(*) AS issue_count
FROM orders WHERE order_approved_at IS NULL
UNION ALL
SELECT 'delivered_missing_customer_date', COUNT(*)
FROM orders WHERE order_status = 'delivered' AND order_delivered_customer_date IS NULL
UNION ALL
SELECT 'orders_without_items', COUNT(*)
FROM orders o LEFT JOIN order_items oi ON oi.order_id = o.order_id WHERE oi.order_id IS NULL
UNION ALL
SELECT 'orders_without_payments', COUNT(*)
FROM orders o LEFT JOIN order_payments op ON op.order_id = o.order_id WHERE op.order_id IS NULL
UNION ALL
SELECT 'duplicate_review_order_ids', COUNT(*) - COUNT(DISTINCT order_id)
FROM order_reviews
UNION ALL
SELECT 'products_missing_category', COUNT(*)
FROM products WHERE product_category_name IS NULL
UNION ALL
SELECT 'payments_zero_or_negative', COUNT(*)
FROM order_payments WHERE payment_value <= 0;

-- 3. Clean order-level analytical view (delivered orders, deduplicated review score per order)
DROP VIEW IF EXISTS v_order_financials;
CREATE VIEW v_order_financials AS
WITH item_totals AS (
    SELECT
        order_id,
        COUNT(*) AS item_count,
        ROUND(SUM(price), 2) AS item_revenue,
        ROUND(SUM(freight_value), 2) AS freight_total,
        ROUND(SUM(price + freight_value), 2) AS gross_order_value
    FROM order_items
    GROUP BY order_id
),
payment_totals AS (
    SELECT
        order_id,
        ROUND(SUM(payment_value), 2) AS payment_total,
        MAX(payment_installments) AS max_installments
    FROM order_payments
    GROUP BY order_id
),
review_dedup AS (
    SELECT
        order_id,
        ROUND(AVG(review_score), 2) AS review_score
    FROM order_reviews
    GROUP BY order_id
)
SELECT
    o.order_id,
    o.customer_id,
    c.customer_unique_id,
    c.customer_state,
    c.customer_city,
    o.order_status,
    SUBSTR(o.order_purchase_timestamp, 1, 7) AS order_month,
    o.order_purchase_timestamp,
    o.order_delivered_customer_date,
    o.order_estimated_delivery_date,
    it.item_count,
    it.item_revenue,
    it.freight_total,
    it.gross_order_value,
    pt.payment_total,
    pt.max_installments,
    rd.review_score,
    CASE
        WHEN o.order_delivered_customer_date IS NOT NULL
         AND o.order_estimated_delivery_date IS NOT NULL
        THEN CAST(
            JULIANDAY(SUBSTR(o.order_delivered_customer_date, 1, 10))
            - JULIANDAY(SUBSTR(o.order_estimated_delivery_date, 1, 10))
            AS INTEGER
        )
        ELSE NULL
    END AS delivery_delay_days,
    CASE
        WHEN o.order_delivered_customer_date IS NOT NULL
         AND o.order_purchase_timestamp IS NOT NULL
        THEN ROUND(
            JULIANDAY(o.order_delivered_customer_date)
            - JULIANDAY(o.order_purchase_timestamp),
            1
        )
        ELSE NULL
    END AS delivery_lead_days
FROM orders o
INNER JOIN customers c ON c.customer_id = o.customer_id
INNER JOIN item_totals it ON it.order_id = o.order_id
LEFT JOIN payment_totals pt ON pt.order_id = o.order_id
LEFT JOIN review_dedup rd ON rd.order_id = o.order_id;
