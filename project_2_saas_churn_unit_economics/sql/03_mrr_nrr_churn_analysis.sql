-- ============================================================================
-- Project 2: CloudPulse B2B SaaS Churn & Unit Economics
-- File: 03_mrr_nrr_churn_analysis.sql
-- Purpose: MRR Waterfall, Net Revenue Retention (NRR), Unit Economics & Risk Watchlist
-- ============================================================================

-- Q1. Monthly Company-Wide MRR Waterfall (2025-2026)
SELECT
    billing_month,
    ROUND(SUM(new_mrr), 2) AS new_mrr,
    ROUND(SUM(expansion_mrr), 2) AS expansion_mrr,
    ROUND(SUM(contraction_mrr), 2) AS contraction_mrr,
    ROUND(SUM(churned_mrr), 2) AS churned_mrr,
    ROUND(SUM(new_mrr + expansion_mrr + contraction_mrr + churned_mrr), 2) AS net_new_mrr,
    ROUND(SUM(ending_mrr), 2) AS ending_mrr,
    ROUND(SUM(ending_mrr) * 12, 2) AS ending_arr,
    SUM(active_accounts) AS active_accounts,
    SUM(churned_accounts) AS churned_accounts
FROM vw_mrr_waterfall
GROUP BY billing_month
ORDER BY billing_month;

-- Q2. Unit Economics & Retention Benchmarks by Plan Tier
WITH tier_bill AS (
    SELECT
        plan_tier,
        ROUND(AVG(CASE WHEN movement_type != 'Churned' THEN mrr_usd END), 2) AS arpu_mrr,
        SUM(CASE WHEN movement_type != 'Churned' THEN 1 ELSE 0 END) AS active_account_months,
        SUM(CASE WHEN movement_type = 'Churned' THEN 1 ELSE 0 END) AS churned_events,
        ROUND(SUM(CASE WHEN movement_type = 'Expansion' THEN mrr_delta_usd ELSE 0 END), 2) AS total_expansion,
        ROUND(SUM(CASE WHEN movement_type = 'Contraction' THEN ABS(mrr_delta_usd) ELSE 0 END), 2) AS total_contraction,
        ROUND(SUM(CASE WHEN movement_type = 'Churned' THEN prev_mrr_usd ELSE 0 END), 2) AS total_churned_mrr,
        ROUND(SUM(CASE WHEN movement_type != 'New' THEN prev_mrr_usd ELSE 0 END), 2) AS starting_mrr_pool
    FROM fact_billing_monthly
    GROUP BY plan_tier
),
tier_cac AS (
    SELECT plan_tier, ROUND(AVG(cac_usd), 2) AS avg_cac, COUNT(*) AS total_accounts
    FROM dim_accounts
    GROUP BY plan_tier
)
SELECT
    b.plan_tier,
    c.total_accounts,
    b.arpu_mrr,
    c.avg_cac,
    ROUND(100.0 * b.churned_events / NULLIF(b.active_account_months + b.churned_events, 0), 2) AS monthly_logo_churn_pct,
    ROUND(100.0 * (b.starting_mrr_pool + b.total_expansion - b.total_contraction - b.total_churned_mrr) / NULLIF(b.starting_mrr_pool, 0), 2) AS net_revenue_retention_pct,
    ROUND((b.arpu_mrr * 0.82) / NULLIF(1.0 * b.churned_events / (b.active_account_months + b.churned_events), 0), 2) AS implied_ltv_usd,
    ROUND(((b.arpu_mrr * 0.82) / NULLIF(1.0 * b.churned_events / (b.active_account_months + b.churned_events), 0)) / NULLIF(c.avg_cac, 0), 2) AS ltv_to_cac_ratio,
    ROUND(c.avg_cac / NULLIF(b.arpu_mrr * 0.82, 0), 1) AS cac_payback_months
FROM tier_bill b
JOIN tier_cac c ON b.plan_tier = c.plan_tier
ORDER BY b.arpu_mrr DESC;

-- Q3. Churn Driver Comparison: Onboarding & Seat Utilization Impact
SELECT
    onboarding_completed,
    CASE WHEN avg_seat_utilization < 0.40 THEN 'Low Utilization (<40%)' ELSE 'Healthy Utilization (>=40%)' END AS utilization_band,
    COUNT(*) AS accounts,
    SUM(is_churned) AS churned_accounts,
    ROUND(100.0 * SUM(is_churned) / COUNT(*), 2) AS cumulative_churn_rate_pct,
    ROUND(AVG(sla_breaches), 2) AS avg_sla_breaches,
    ROUND(AVG(avg_csat), 2) AS avg_csat
FROM vw_account_health_latest
GROUP BY onboarding_completed, utilization_band
ORDER BY cumulative_churn_rate_pct DESC;

-- Q4. Active High-Risk Accounts Watchlist (Proactive Customer Success Intervention)
SELECT
    account_id,
    company_name,
    plan_tier,
    industry,
    latest_mrr,
    ROUND(latest_mrr * 12, 2) AS at_risk_arr,
    onboarding_completed,
    ROUND(avg_seat_utilization * 100, 1) AS seat_utilization_pct,
    sla_breaches,
    avg_csat
FROM vw_account_health_latest
WHERE is_churned = 0
  AND (avg_seat_utilization < 0.40 OR onboarding_completed = 0 OR sla_breaches >= 1)
ORDER BY at_risk_arr DESC
LIMIT 25;
