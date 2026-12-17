-- ============================================================================
-- Project 1: NovaCart Omnichannel Retail & Customer Revenue Intelligence
-- File: 03_kpi_and_cohort_analysis.sql
-- Purpose: Business Intelligence queries (CTEs, Window Functions, YoY, RFM, Cohorts)
-- ============================================================================

-- Q1. Executive Yearly & Channel Margin Performance
SELECT
    order_year,
    sales_channel,
    COUNT(*) AS total_orders,
    ROUND(SUM(net_revenue), 2) AS net_revenue,
    ROUND(SUM(gross_profit), 2) AS gross_profit,
    ROUND(SUM(net_profit), 2) AS net_profit,
    ROUND(100.0 * SUM(gross_profit) / NULLIF(SUM(net_revenue), 0), 2) AS gross_margin_pct,
    ROUND(100.0 * SUM(net_profit) / NULLIF(SUM(net_revenue), 0), 2) AS net_margin_pct,
    ROUND(100.0 * SUM(is_returned) / COUNT(*), 2) AS return_rate_pct,
    ROUND(AVG(discount_pct) * 100.0, 2) AS avg_discount_pct
FROM vw_order_enriched
GROUP BY order_year, sales_channel
ORDER BY order_year, net_revenue DESC;

-- Q2. Monthly Revenue Trend with MoM Growth & Running Cumulative Revenue (Window Functions)
WITH monthly_totals AS (
    SELECT
        order_month,
        ROUND(SUM(net_revenue), 2) AS net_revenue,
        ROUND(SUM(net_profit), 2) AS net_profit,
        COUNT(*) AS orders
    FROM fact_orders
    GROUP BY order_month
)
SELECT
    order_month,
    orders,
    net_revenue,
    net_profit,
    LAG(net_revenue) OVER (ORDER BY order_month) AS prev_month_revenue,
    ROUND(
        100.0 * (net_revenue - LAG(net_revenue) OVER (ORDER BY order_month))
        / NULLIF(LAG(net_revenue) OVER (ORDER BY order_month), 0),
        2
    ) AS mom_growth_pct,
    ROUND(SUM(net_revenue) OVER (ORDER BY order_month), 2) AS cumulative_revenue
FROM monthly_totals
ORDER BY order_month;

-- Q3. Regional Target Attainment & Variance Ranking
SELECT
    region,
    COUNT(DISTINCT order_month) AS months_tracked,
    ROUND(SUM(net_revenue), 2) AS actual_revenue,
    ROUND(SUM(revenue_target), 2) AS target_revenue,
    ROUND(SUM(net_revenue) - SUM(revenue_target), 2) AS variance_usd,
    ROUND(100.0 * (SUM(net_revenue) - SUM(revenue_target)) / NULLIF(SUM(revenue_target), 0), 2) AS variance_pct,
    ROUND(100.0 * AVG(gross_margin_pct), 2) AS avg_gross_margin_pct,
    ROUND(100.0 * AVG(return_rate), 2) AS avg_return_rate_pct
FROM vw_monthly_regional_kpis
GROUP BY region
ORDER BY variance_pct DESC;

-- Q4. Category Margin & Return Risk Diagnosis (Top & Bottom Performers)
SELECT
    category,
    sub_category,
    COUNT(*) AS order_count,
    ROUND(SUM(net_revenue), 2) AS net_revenue,
    ROUND(SUM(net_profit), 2) AS net_profit,
    ROUND(100.0 * SUM(net_profit) / NULLIF(SUM(net_revenue), 0), 2) AS net_margin_pct,
    ROUND(100.0 * SUM(is_returned) / COUNT(*), 2) AS return_rate_pct,
    DENSE_RANK() OVER (ORDER BY SUM(net_profit) DESC) AS profit_rank
FROM vw_order_enriched
GROUP BY category, sub_category
ORDER BY net_profit DESC;

-- Q5. SQL RFM Customer Segmentation (Recency, Frequency, Monetary)
WITH customer_rfm_raw AS (
    SELECT
        customer_id,
        CAST(julianday('2026-12-01') - julianday(MAX(order_date)) AS INTEGER) AS recency_days,
        COUNT(CASE WHEN is_returned = 0 THEN 1 END) AS frequency,
        ROUND(SUM(net_revenue), 2) AS monetary
    FROM fact_orders
    GROUP BY customer_id
    HAVING frequency > 0
),
rfm_scores AS (
    SELECT
        customer_id,
        recency_days,
        frequency,
        monetary,
        NTILE(4) OVER (ORDER BY recency_days DESC) AS r_score,
        NTILE(4) OVER (ORDER BY frequency ASC) AS f_score,
        NTILE(4) OVER (ORDER BY monetary ASC) AS m_score
    FROM customer_rfm_raw
)
SELECT
    CASE
        WHEN r_score >= 3 AND f_score >= 3 AND m_score >= 3 THEN 'Champions'
        WHEN f_score >= 3 AND m_score >= 2 THEN 'Loyal Customers'
        WHEN r_score >= 3 AND f_score <= 2 THEN 'Recent / Promising'
        WHEN r_score = 2 THEN 'At Risk'
        ELSE 'Hibernating / Lost'
    END AS rfm_segment,
    COUNT(*) AS customer_count,
    ROUND(AVG(recency_days), 1) AS avg_recency_days,
    ROUND(AVG(frequency), 2) AS avg_orders,
    ROUND(AVG(monetary), 2) AS avg_ltv,
    ROUND(SUM(monetary), 2) AS total_segment_revenue
FROM rfm_scores
GROUP BY rfm_segment
ORDER BY total_segment_revenue DESC;
