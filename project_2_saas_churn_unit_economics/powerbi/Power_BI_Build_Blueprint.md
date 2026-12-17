# Power BI Desktop Build Blueprint — CloudPulse B2B SaaS

Follow this 5-minute guide to assemble `CloudPulse_SaaS.pbix` in Power BI Desktop using the pre-built **Power Query M scripts**, **JSON Theme**, and **DAX Measures**.

---

## Step 1: Load Data via Power Query Parameter (2 Minutes)
1. Open **Power BI Desktop** → **Home → Transform data → Manage Parameters → New Parameter**.
   - **Name:** `pDataFolder` | **Type:** `Text`
   - **Current Value:** `<your-local-repo-path>\project_2_saas_churn_unit_economics\data\cleaned`
2. In Power Query Editor, create 5 blank queries (**New Source → Blank Query → Advanced Editor**) and paste each section from [`PowerQuery_M_Scripts.pq`](PowerQuery_M_Scripts.pq):
   - `dim_accounts`
   - `fact_billing_monthly`
   - `fact_usage_monthly`
   - `fact_support_tickets`
   - `account_risk_watchlist`
3. Click **Close & Apply**.

## Step 2: Configure Relationships
Open **Model View** and verify these active `1:*` relationships on `account_id`:
- `dim_accounts[account_id]` → `fact_billing_monthly[account_id]`
- `dim_accounts[account_id]` → `fact_usage_monthly[account_id]`
- `dim_accounts[account_id]` → `fact_support_tickets[account_id]`
- `dim_accounts[account_id]` → `account_risk_watchlist[account_id]` (1:1)

## Step 3: Apply Executive Theme & Create DAX Measures
1. Go to **View → Themes → Browse for themes** and select [`Theme_Executive_SaaS.json`](Theme_Executive_SaaS.json).
2. Create a `_Measures` table and paste all DAX formulas from [`DAX_Measures_and_Data_Model.md`](DAX_Measures_and_Data_Model.md).

---

## Step 4: Page-by-Page Visual Layout

### Page 1: MRR Waterfall & Executive Unit Economics
- **Top Slicer Bar:** `dim_accounts[plan_tier]`, `dim_accounts[industry]`, `dim_accounts[onboarding_completed]`
- **Row 1 — 5 KPI Cards:**
  - `[Ending MRR]`, `[Ending ARR]`, `[Net Revenue Retention %]`, `[Monthly Logo Churn %]`, `[Implied LTV]`
- **Row 2 Left — Stacked Column Chart (`Monthly MRR Movements`):**
  - X-axis: `fact_billing_monthly[billing_month]`
  - Y-axis: `[New MRR]`, `[Expansion MRR]`, `[Churned MRR]`
- **Row 2 Right — Clustered Bar Chart (`LTV vs. CAC by Plan Tier`):**
  - Y-axis: `dim_accounts[plan_tier]`
  - X-axis: `[Implied LTV]`, `AVERAGE(dim_accounts[cac_usd])`

### Page 2: Churn Drivers & Active Risk Watchlist
- **Top Left — Clustered Bar Chart (`Churn Rate by Onboarding & Utilization`):**
  - Y-axis: `dim_accounts[onboarding_completed]`
  - X-axis: `[Monthly Logo Churn %]`
- **Bottom / Full-Width — Table Visual (`High-Risk Accounts Watchlist`):**
  - Columns: `account_id`, `company_name`, `plan_tier`, `industry`, `at_risk_arr`, `avg_seat_utilization`, `sla_breaches`, `churn_risk_score`, `risk_tier`
  - Filter: `risk_tier` in (`Critical`, `High`), sorted descending by `churn_risk_score` and `at_risk_arr`.

---

## Step 5: Save & Export Screenshots for GitHub
1. Save your workbook as `powerbi/CloudPulse_SaaS.pbix`.
2. Export dashboard screenshots to `assets/screenshots/` for your GitHub `README.md`.
