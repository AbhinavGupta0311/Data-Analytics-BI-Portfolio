-- ============================================================================
-- Project 2: CloudPulse B2B SaaS Churn & Unit Economics
-- File: 02_data_quality_checks.sql
-- ============================================================================

SELECT 'dim_accounts_duplicates' AS check_name, COUNT(*) - COUNT(DISTINCT account_id) AS issue_count FROM dim_accounts
UNION ALL
SELECT 'fact_billing_duplicates', COUNT(*) - COUNT(DISTINCT invoice_id) FROM fact_billing_monthly
UNION ALL
SELECT 'null_cac_remaining', COUNT(*) FROM dim_accounts WHERE cac_usd IS NULL
UNION ALL
SELECT 'negative_mrr_remaining', COUNT(*) FROM fact_billing_monthly WHERE mrr_usd < 0
UNION ALL
SELECT 'orphan_billing_accounts', COUNT(*) FROM fact_billing_monthly b LEFT JOIN dim_accounts a ON b.account_id = a.account_id WHERE a.account_id IS NULL
UNION ALL
SELECT 'response_time_outliers_remaining', COUNT(*) FROM fact_support_tickets WHERE first_response_hrs > 200;
