-- 02_kpis_and_trends.sql
-- Headline KPIs, monthly trends (GMV, orders, AOV, MoM growth), and top categories/states.
-- Excludes partial boundary months (2016-09..2016-12 and 2018-09+) in trend comparisons where noted.

-- 1. Overall delivered KPI summary
SELECT
    COUNT(*) AS delivered_orders,
    COUNT(DISTINCT customer_unique_id) AS unique_buyers,
    ROUND(SUM(item_revenue), 2) AS item_revenue_brl,
    ROUND(SUM(freight_total), 2) AS freight_total_brl,
    ROUND(SUM(gross_order_value), 2) AS total_gmv_brl,
    ROUND(AVG(gross_order_value), 2) AS avg_order_value_brl,
    ROUND(100.0 * SUM(freight_total) / SUM(gross_order_value), 2) AS freight_share_pct,
    ROUND(AVG(delivery_lead_days), 1) AS avg_delivery_days,
    ROUND(AVG(review_score), 2) AS avg_review_score
FROM v_order_financials
WHERE order_status = 'delivered';

-- 2. Monthly GMV, delivered orders, AOV, active buyers, and MoM GMV change (full window 2017-01..2018-08)
WITH monthly AS (
    SELECT
        order_month,
        COUNT(*) AS delivered_orders,
        COUNT(DISTINCT customer_unique_id) AS active_buyers,
        ROUND(SUM(item_revenue), 2) AS item_revenue_brl,
        ROUND(SUM(freight_total), 2) AS freight_brl,
        ROUND(SUM(gross_order_value), 2) AS gmv_brl,
        ROUND(AVG(gross_order_value), 2) AS aov_brl,
        ROUND(AVG(review_score), 2) AS avg_review
    FROM v_order_financials
    WHERE order_status = 'delivered'
      AND order_month BETWEEN '2017-01' AND '2018-08'
    GROUP BY order_month
)
SELECT
    order_month,
    delivered_orders,
    active_buyers,
    item_revenue_brl,
    freight_brl,
    gmv_brl,
    aov_brl,
    avg_review,
    ROUND(
        100.0 * (gmv_brl - LAG(gmv_brl) OVER (ORDER BY order_month))
        / NULLIF(LAG(gmv_brl) OVER (ORDER BY order_month), 0),
        1
    ) AS mom_gmv_pct
FROM monthly
ORDER BY order_month;

-- 3. Top 12 English product categories by delivered item revenue
SELECT
    COALESCE(ct.product_category_name_english, p.product_category_name, 'uncategorized') AS category_en,
    COUNT(DISTINCT o.order_id) AS orders,
    COUNT(*) AS units_sold,
    ROUND(SUM(oi.price), 2) AS item_revenue_brl,
    ROUND(SUM(oi.freight_value), 2) AS freight_brl,
    ROUND(AVG(oi.price), 2) AS avg_item_price_brl,
    ROUND(AVG(o.review_score), 2) AS avg_review_score
FROM order_items oi
INNER JOIN v_order_financials o ON o.order_id = oi.order_id
INNER JOIN products p ON p.product_id = oi.product_id
LEFT JOIN category_translation ct ON ct.product_category_name = p.product_category_name
WHERE o.order_status = 'delivered'
GROUP BY category_en
ORDER BY item_revenue_brl DESC
LIMIT 12;

-- 4. Top 10 states by GMV with delivery lead time and review score
SELECT
    customer_state,
    COUNT(*) AS delivered_orders,
    COUNT(DISTINCT customer_unique_id) AS unique_buyers,
    ROUND(SUM(gross_order_value), 2) AS gmv_brl,
    ROUND(100.0 * SUM(gross_order_value) / (SELECT SUM(gross_order_value) FROM v_order_financials WHERE order_status = 'delivered'), 1) AS gmv_share_pct,
    ROUND(AVG(delivery_lead_days), 1) AS avg_delivery_days,
    ROUND(100.0 * SUM(CASE WHEN delivery_delay_days > 0 THEN 1 ELSE 0 END) / COUNT(*), 1) AS late_delivery_pct,
    ROUND(AVG(review_score), 2) AS avg_review_score
FROM v_order_financials
WHERE order_status = 'delivered'
GROUP BY customer_state
ORDER BY gmv_brl DESC
LIMIT 10;
