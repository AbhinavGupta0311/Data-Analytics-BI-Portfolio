-- ============================================================================
-- Project 2: CloudPulse B2B SaaS Churn & Unit Economics
-- File: 01_saas_schema.sql
-- Purpose: Indexes and reusable SaaS MRR Waterfall & Health Views
-- ============================================================================

CREATE INDEX IF NOT EXISTS idx_bill_month ON fact_billing_monthly(billing_month);
CREATE INDEX IF NOT EXISTS idx_bill_acc ON fact_billing_monthly(account_id);
CREATE INDEX IF NOT EXISTS idx_usage_acc_m ON fact_usage_monthly(account_id, usage_month);
CREATE INDEX IF NOT EXISTS idx_tkt_acc ON fact_support_tickets(account_id);

DROP VIEW IF EXISTS vw_mrr_waterfall;
CREATE VIEW vw_mrr_waterfall AS
SELECT
    billing_month,
    plan_tier,
    ROUND(SUM(CASE WHEN movement_type = 'New' THEN mrr_usd ELSE 0 END), 2) AS new_mrr,
    ROUND(SUM(CASE WHEN movement_type = 'Expansion' THEN mrr_delta_usd ELSE 0 END), 2) AS expansion_mrr,
    ROUND(SUM(CASE WHEN movement_type = 'Contraction' THEN mrr_delta_usd ELSE 0 END), 2) AS contraction_mrr,
    ROUND(SUM(CASE WHEN movement_type = 'Churned' THEN -prev_mrr_usd ELSE 0 END), 2) AS churned_mrr,
    ROUND(SUM(mrr_usd), 2) AS ending_mrr,
    COUNT(DISTINCT CASE WHEN movement_type != 'Churned' THEN account_id END) AS active_accounts,
    COUNT(DISTINCT CASE WHEN movement_type = 'Churned' THEN account_id END) AS churned_accounts
FROM fact_billing_monthly
GROUP BY billing_month, plan_tier;

DROP VIEW IF EXISTS vw_account_health_latest;
CREATE VIEW vw_account_health_latest AS
WITH latest_bill AS (
    SELECT *,
           ROW_NUMBER() OVER (PARTITION BY account_id ORDER BY billing_month DESC) AS rn
    FROM fact_billing_monthly
),
usage_agg AS (
    SELECT
        account_id,
        ROUND(AVG(seat_utilization_pct), 4) AS avg_seat_utilization,
        ROUND(AVG(monthly_logins), 1) AS avg_monthly_logins,
        SUM(reports_exported) AS total_reports_exported
    FROM fact_usage_monthly
    GROUP BY account_id
),
tkt_agg AS (
    SELECT
        account_id,
        COUNT(*) AS total_tickets,
        SUM(sla_breached) AS sla_breaches,
        ROUND(AVG(csat_score), 2) AS avg_csat
    FROM fact_support_tickets
    GROUP BY account_id
)
SELECT
    a.account_id,
    a.company_name,
    a.signup_date,
    a.plan_tier,
    a.industry,
    a.acquisition_channel,
    a.country,
    a.licensed_seats,
    a.cac_usd,
    a.onboarding_completed,
    b.billing_month AS latest_month,
    b.mrr_usd AS latest_mrr,
    b.prev_mrr_usd AS pre_churn_or_current_mrr,
    CASE WHEN b.movement_type = 'Churned' THEN 1 ELSE 0 END AS is_churned,
    COALESCE(u.avg_seat_utilization, 0) AS avg_seat_utilization,
    COALESCE(u.avg_monthly_logins, 0) AS avg_monthly_logins,
    COALESCE(u.total_reports_exported, 0) AS total_reports_exported,
    COALESCE(t.total_tickets, 0) AS total_tickets,
    COALESCE(t.sla_breaches, 0) AS sla_breaches,
    t.avg_csat
FROM dim_accounts a
JOIN latest_bill b ON a.account_id = b.account_id AND b.rn = 1
LEFT JOIN usage_agg u ON a.account_id = u.account_id
LEFT JOIN tkt_agg t ON a.account_id = t.account_id;
