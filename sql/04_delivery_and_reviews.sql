-- 04_delivery_and_reviews.sql
-- Delivery timeliness vs review scores and payment method breakdown.

-- 1. Delivery timeliness buckets vs average review score and 1-star share
SELECT
    CASE
        WHEN delivery_delay_days <= -1 THEN 'Early (1+ days)'
        WHEN delivery_delay_days = 0 THEN 'On time'
        WHEN delivery_delay_days BETWEEN 1 AND 3 THEN '1-3 days late'
        WHEN delivery_delay_days BETWEEN 4 AND 7 THEN '4-7 days late'
        ELSE '8+ days late'
    END AS delivery_bucket,
    COUNT(*) AS orders,
    ROUND(100.0 * COUNT(*) / (
        SELECT COUNT(*) FROM v_order_financials
        WHERE order_status = 'delivered' AND delivery_delay_days IS NOT NULL AND review_score IS NOT NULL
    ), 1) AS order_share_pct,
    ROUND(AVG(review_score), 2) AS avg_review_score,
    ROUND(100.0 * SUM(CASE WHEN review_score <= 1.5 THEN 1 ELSE 0 END) / COUNT(*), 1) AS one_star_pct
FROM v_order_financials
WHERE order_status = 'delivered'
  AND delivery_delay_days IS NOT NULL
  AND review_score IS NOT NULL
GROUP BY delivery_bucket
ORDER BY
    CASE delivery_bucket
        WHEN 'Early (1+ days)' THEN 1
        WHEN 'On time' THEN 2
        WHEN '1-3 days late' THEN 3
        WHEN '4-7 days late' THEN 4
        ELSE 5
    END;

-- 2. Payment method share and average installments (delivered orders)
SELECT
    op.payment_type,
    COUNT(*) AS payment_records,
    ROUND(SUM(op.payment_value), 2) AS total_value_brl,
    ROUND(100.0 * SUM(op.payment_value) / (
        SELECT SUM(p2.payment_value)
        FROM order_payments p2
        INNER JOIN orders o2 ON o2.order_id = p2.order_id
        WHERE o2.order_status = 'delivered'
    ), 1) AS value_share_pct,
    ROUND(AVG(op.payment_installments), 1) AS avg_installments
FROM order_payments op
INNER JOIN orders o ON o.order_id = op.order_id
WHERE o.order_status = 'delivered'
GROUP BY op.payment_type
ORDER BY total_value_brl DESC;

-- 3. Worst states by late-delivery rate (minimum 500 delivered orders)
SELECT
    customer_state,
    COUNT(*) AS delivered_orders,
    ROUND(AVG(delivery_lead_days), 1) AS avg_delivery_days,
    ROUND(100.0 * SUM(CASE WHEN delivery_delay_days > 0 THEN 1 ELSE 0 END) / COUNT(*), 1) AS late_delivery_pct,
    ROUND(AVG(review_score), 2) AS avg_review_score
FROM v_order_financials
WHERE order_status = 'delivered'
  AND delivery_delay_days IS NOT NULL
GROUP BY customer_state
HAVING COUNT(*) >= 500
ORDER BY late_delivery_pct DESC
LIMIT 10;
