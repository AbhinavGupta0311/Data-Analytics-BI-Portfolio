# Data Cleaning & Quality Audit Log — CloudPulse SaaS

## 1. Accounts (`dim_accounts`)
- **Raw rows:** 2,224
- **Duplicate accounts removed:** 24
- **Country codes standardized (`USA`→`United States`, `UK`→`United Kingdom`, `DE`→`Germany`):** 29
- **Missing `cac_usd` imputed via `(plan_tier, acquisition_channel)` median:** 35
- **Cleaned rows:** 2,200

## 2. Subscriptions & Billing (`fact_billing_monthly`)
- **Raw rows:** 23,273
- **Duplicate invoices removed:** 60
- **Currency symbols (`$`) stripped from `mrr_usd`:** 140
- **Quarantined negative MRR glitches (`data/cleaned/quarantined_billing.csv`):** 18
- **Cleaned rows:** 23,195

## 3. Support Tickets (`fact_support_tickets`)
- **Raw rows:** 5,090
- **Extreme `first_response_hrs` logging outliers (`>200h`) winsorized to priority median:** 20
- **Missing `csat_score` preserved as `NULL` with `csat_responded = 0` flag (prevents artificial score distortion):** 120
- **Cleaned rows:** 5,090
