-- ============================================================================
-- Project 1: NovaCart Omnichannel Retail & Customer Revenue Intelligence
-- File: 02_data_quality_checks.sql
-- Purpose: Post-ETL SQL verification assertions for data integrity
-- ============================================================================

-- 1. Check primary key uniqueness across all star-schema tables
SELECT 'dim_customers_duplicates' AS check_name, COUNT(*) - COUNT(DISTINCT customer_id) AS issue_count FROM dim_customers
UNION ALL
SELECT 'dim_products_duplicates', COUNT(*) - COUNT(DISTINCT product_id) FROM dim_products
UNION ALL
SELECT 'fact_orders_duplicates', COUNT(*) - COUNT(DISTINCT order_id) FROM fact_orders;

-- 2. Referential integrity checks (orphan foreign keys)
SELECT 'orphan_customer_fk' AS check_name, COUNT(*) AS issue_count
FROM fact_orders o
LEFT JOIN dim_customers c ON o.customer_id = c.customer_id
WHERE c.customer_id IS NULL
UNION ALL
SELECT 'orphan_product_fk', COUNT(*)
FROM fact_orders o
LEFT JOIN dim_products p ON o.product_id = p.product_id
WHERE p.product_id IS NULL;

-- 3. Domain & range validity checks
SELECT 'invalid_quantity_or_price' AS check_name, COUNT(*) AS issue_count
FROM fact_orders
WHERE quantity <= 0 OR unit_price <= 0 OR discount_pct < 0 OR discount_pct > 0.5
UNION ALL
SELECT 'invalid_delivery_days', COUNT(*)
FROM fact_orders
WHERE delivery_days < 0 OR delivery_days > 60;
