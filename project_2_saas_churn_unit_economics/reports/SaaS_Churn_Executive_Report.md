# Executive Analytics Report — CloudPulse B2B SaaS Churn & Unit Economics

**Reporting Period:** January 2025 – November 2026 | **Dataset Scope:** 2,200 Accounts, 23,195 Billing Invoices, 23,213 Usage Snapshots, 5,090 Support Tickets  
**Prepared By:** Data Analytics Portfolio Project | **Tools:** Python (Pandas, NumPy), SQLite SQL, Excel, Interactive BI Dashboard

---

## 1. Executive Summary

CloudPulse grew Annual Recurring Revenue (**ARR**) **3.83x** over the 23-month observation window to **\$4,630,192.56** (**\$385,849.38 ending MRR** across **1,198** active B2B accounts in November 2026). However, trailing-quarter ARR flattened as logo churn outpaced new bookings—concentrated heavily in the **Growth** tier (**5.43%** monthly logo churn, **94.19%** Net Revenue Retention).

By joining billing movements (`fact_billing_monthly`) with product adoption telemetry (`fact_usage_monthly`) and support SLA logs (`fact_support_tickets`), three actionable churn levers emerge:
1. **Onboarding Completion Is the #1 Retention Gate:** Accounts that fail to complete onboarding suffer **76.34%** cumulative churn (when coupled with `< 40%` seat utilization) and **71.49%** churn even with healthy utilization—compared to **35.80%** for onboarded accounts.
2. **Seat Utilization Predicts Renewal:** Retained accounts average **70.2%** seat utilization versus **59.1%** among churned accounts.
3. **Support SLA Breaches Double Monthly Churn Hazard:** Account-months with a support SLA breach exhibit a **10.11%** monthly churn rate (`870` account-months) versus **4.53%** without SLA breaches (`20,126` account-months)—a **2.23x** hazard multiplier.

---

## 2. Unit Economics by Plan Tier (82% SaaS Gross Margin)

| Plan Tier | Total Accounts | ARPU (MRR) | Avg CAC | Monthly Logo Churn | NRR % | Implied LTV | LTV : CAC | CAC Payback |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Enterprise** | 295 | \$1,078.04 | \$2,396.16 | 1.77% | **98.46%** | \$49,945.59 | **20.84x** | 2.7 mo |
| **Growth** | 805 | \$240.62 | \$626.46 | **5.43%** | **94.19%** | \$3,636.99 | 5.81x | 3.2 mo |
| **Starter** | 1,100 | \$60.60 | \$164.88 | 4.36% | 95.54% | \$1,139.08 | 6.91x | 3.3 mo |

---

## 3. Data Quality & Methodology Highlights

- **ETL Hygiene (`src/01_saas_etl_cleaning.py`):** Removed `24` duplicate accounts and `60` duplicate invoices, standardized `29` country abbreviations (`USA`, `UK`, `DE`), imputed `35` missing `cac_usd` values via `(plan_tier, acquisition_channel)` medians, parsed `140` `$` currency strings, quarantined `18` negative-MRR glitches, winsorized `20` `first_response_hrs` outliers (`9999h`), and flagged `120` non-respondent CSAT scores (`csat_responded = 0`) without fabricating zero values.
- **Survivorship Bias Mitigation:** Instead of comparing cumulative ticket counts across unequal customer lifespans, SLA impact was evaluated on an **account-month hazard basis** (`10.11%` vs. `4.53%`).
- **Post-ETL SQL Verification:** All `6` SQL integrity checks passed with `0` violations.

---

## 4. Proactive Intervention Watchlist & Recommendations

1. **Deploy Customer Success Playbooks on 142 Critical/High-Risk Active Accounts:** Our scoring model flags **142 active accounts** representing **\$363,154.44 in At-Risk ARR**. Saving 30% of this cohort preserves **~\$109K ARR**.
2. **Mandate Guided Onboarding for Growth Tier within Day 14:** Reducing Growth tier monthly churn from **5.43%** toward **3.5%** raises Growth LTV from **\$3,637** to **~\$5,637** and pushes blended NRR above **100%**.
3. **Auto-Escalate High/Urgent Tickets Before the 4-Hour SLA Cliff:** Eliminating SLA breaches halves monthly churn hazard (**10.11% → 4.53%**) and raises CSAT (`3.75` vs. `4.36`).
