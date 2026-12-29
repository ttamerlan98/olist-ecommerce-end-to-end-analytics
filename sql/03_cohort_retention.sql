-- 03_cohort_retention.sql
-- Real repeat-purchase and monthly cohort retention keyed by customer_unique_id.

-- 1. Repeat buyer summary (delivered orders)
WITH buyer_orders AS (
    SELECT
        customer_unique_id,
        COUNT(*) AS order_count,
        SUM(gross_order_value) AS lifetime_gmv
    FROM v_order_financials
    WHERE order_status = 'delivered'
    GROUP BY customer_unique_id
)
SELECT
    CASE
        WHEN order_count = 1 THEN '1 order (one-time)'
        WHEN order_count = 2 THEN '2 orders'
        ELSE '3+ orders'
    END AS buyer_segment,
    COUNT(*) AS customers,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM buyer_orders), 2) AS customer_share_pct,
    ROUND(SUM(lifetime_gmv), 2) AS segment_gmv_brl,
    ROUND(AVG(lifetime_gmv), 2) AS avg_ltv_brl
FROM buyer_orders
GROUP BY buyer_segment
ORDER BY customer_share_pct DESC;

-- 2. Cohort retention view (cohort_month = month of first delivered purchase)
DROP VIEW IF EXISTS v_cohort_retention;
CREATE VIEW v_cohort_retention AS
WITH first_order AS (
    SELECT
        customer_unique_id,
        MIN(order_month) AS cohort_month
    FROM v_order_financials
    WHERE order_status = 'delivered'
      AND order_month BETWEEN '2017-01' AND '2018-06'
    GROUP BY customer_unique_id
),
activity AS (
    SELECT DISTINCT
        f.customer_unique_id,
        f.cohort_month,
        o.order_month,
        (
            (CAST(SUBSTR(o.order_month, 1, 4) AS INTEGER) - CAST(SUBSTR(f.cohort_month, 1, 4) AS INTEGER)) * 12
            + (CAST(SUBSTR(o.order_month, 6, 2) AS INTEGER) - CAST(SUBSTR(f.cohort_month, 6, 2) AS INTEGER))
        ) AS month_offset
    FROM first_order f
    INNER JOIN v_order_financials o
        ON o.customer_unique_id = f.customer_unique_id
       AND o.order_status = 'delivered'
       AND o.order_month >= f.cohort_month
       AND o.order_month <= '2018-08'
),
cohort_sizes AS (
    SELECT
        cohort_month,
        COUNT(*) AS cohort_size
    FROM first_order
    GROUP BY cohort_month
)
SELECT
    a.cohort_month,
    cs.cohort_size,
    a.month_offset,
    COUNT(DISTINCT a.customer_unique_id) AS retained_customers,
    ROUND(100.0 * COUNT(DISTINCT a.customer_unique_id) / cs.cohort_size, 2) AS retention_pct
FROM activity a
INNER JOIN cohort_sizes cs ON cs.cohort_month = a.cohort_month
WHERE a.month_offset BETWEEN 0 AND 6
GROUP BY a.cohort_month, cs.cohort_size, a.month_offset
ORDER BY a.cohort_month, a.month_offset;

-- 3. Inspect cohort retention table (first 6 months post-acquisition)
SELECT *
FROM v_cohort_retention
WHERE cohort_month BETWEEN '2017-01' AND '2018-02';
