-- ============================================================================
-- Project 1: NovaCart Omnichannel Retail & Customer Revenue Intelligence
-- File: 01_schema_and_views.sql
-- Purpose: Create indexes and reusable analytical BI views on star schema
-- ============================================================================

CREATE INDEX IF NOT EXISTS idx_orders_date ON fact_orders(order_date);
CREATE INDEX IF NOT EXISTS idx_orders_month ON fact_orders(order_month);
CREATE INDEX IF NOT EXISTS idx_orders_cust ON fact_orders(customer_id);
CREATE INDEX IF NOT EXISTS idx_orders_prod ON fact_orders(product_id);
CREATE INDEX IF NOT EXISTS idx_orders_region_ch ON fact_orders(region, sales_channel);

DROP VIEW IF EXISTS vw_order_enriched;
CREATE VIEW vw_order_enriched AS
SELECT
    o.order_id,
    o.order_date,
    o.order_month,
    o.order_quarter,
    o.order_year,
    o.customer_id,
    c.signup_date,
    c.customer_segment,
    c.acquisition_channel,
    c.acquisition_cost,
    o.product_id,
    p.product_name,
    p.category,
    p.sub_category,
    o.sales_channel,
    o.region,
    o.payment_method,
    o.quantity,
    o.unit_price,
    o.unit_cost,
    o.discount_pct,
    o.gross_revenue,
    o.discount_amount,
    o.net_revenue,
    o.cogs,
    o.gross_profit,
    o.shipping_cost,
    o.channel_fee,
    o.net_profit,
    o.delivery_days,
    o.order_status,
    o.is_returned
FROM fact_orders o
JOIN dim_customers c ON o.customer_id = c.customer_id
JOIN dim_products p ON o.product_id = p.product_id;

DROP VIEW IF EXISTS vw_monthly_regional_kpis;
CREATE VIEW vw_monthly_regional_kpis AS
SELECT
    o.order_month,
    o.region,
    COUNT(*) AS total_orders,
    SUM(CASE WHEN o.is_returned = 0 THEN 1 ELSE 0 END) AS completed_orders,
    SUM(o.is_returned) AS returned_orders,
    ROUND(1.0 * SUM(o.is_returned) / COUNT(*), 4) AS return_rate,
    ROUND(SUM(o.net_revenue), 2) AS net_revenue,
    ROUND(SUM(o.gross_profit), 2) AS gross_profit,
    ROUND(SUM(o.net_profit), 2) AS net_profit,
    ROUND(SUM(o.gross_profit) / NULLIF(SUM(o.net_revenue), 0), 4) AS gross_margin_pct,
    ROUND(SUM(o.net_revenue) / NULLIF(SUM(CASE WHEN o.is_returned = 0 THEN 1 ELSE 0 END), 0), 2) AS aov,
    t.revenue_target,
    t.gross_margin_target_pct,
    t.max_return_rate_pct,
    ROUND(SUM(o.net_revenue) - t.revenue_target, 2) AS target_variance,
    ROUND((SUM(o.net_revenue) - t.revenue_target) / NULLIF(t.revenue_target, 0), 4) AS target_variance_pct
FROM fact_orders o
LEFT JOIN fact_monthly_targets t
    ON o.order_month = t.target_month AND o.region = t.region
GROUP BY o.order_month, o.region, t.revenue_target, t.gross_margin_target_pct, t.max_return_rate_pct;
