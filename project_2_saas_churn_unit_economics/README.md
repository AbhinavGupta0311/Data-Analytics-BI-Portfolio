# Project 2: CloudPulse B2B SaaS Churn, Unit Economics & Product Adoption Intelligence

An end-to-end **B2B SaaS & Product Analytics** portfolio project combining multi-table billing, product usage telemetry, and support SLA data to compute **MRR Waterfalls**, **Net Revenue Retention (NRR)**, **LTV:CAC Unit Economics**, **Cohort Retention**, and an **At-Risk ARR Watchlist**.

---

## Business Problem & Key Findings

CloudPulse grew ARR **3.83x** to **\$4.63M** (**\$385,849 MRR**, **1,198** active accounts), yet net ARR growth plateaued in late 2026 due to elevated churn in the **Growth** tier (**5.43%/mo**).

| KPI / Finding | Metric | Strategic Takeaway |
|---|---|---|
| **Latest Ending ARR / MRR** | **\$4,630,192.56 / \$385,849.38** | 3.83x ARR growth across Jan 2025 – Nov 2026 |
| **Enterprise Unit Economics** | **20.84x LTV:CAC \| 98.46% NRR** | \$49,946 LTV vs. \$2,396 CAC; 2.7-month payback |
| **Growth Tier Bottleneck** | **5.43% Churn \| 94.19% NRR** | Highest logo churn & lowest NRR across all tiers |
| **Onboarding & Seat Util Impact** | **76.34% vs. 35.80% Churn** | Incomplete onboarding + `<40%` seat utilization doubles churn |
| **Support SLA Breach Hazard** | **10.11% vs. 4.53% / mo** | SLA breaches trigger a **2.23x** monthly churn hazard |
| **Active At-Risk Watchlist** | **\$363,154.44 At-Risk ARR** | 142 Critical/High-risk active accounts flagged for CS outreach |

---

## Visual Insights

### ARR Trajectory & Monthly MRR Waterfall
![MRR Waterfall and ARR](assets/charts/01_mrr_waterfall_and_arr.png)

### Plan Tier Unit Economics (LTV:CAC & NRR)
![Tier Unit Economics](assets/charts/02_tier_unit_economics.png)

### Churn Drivers: Onboarding, Seat Utilization & Support SLA Hazard
![Churn Drivers and SLA](assets/charts/03_churn_drivers_and_sla.png)

### 2025 SaaS Account Logo Retention Heatmap
![SaaS Cohort Retention](assets/charts/04_saas_cohort_retention.png)

---

## Project Architecture & Deliverables

- **Raw & Cleaned Data (`data/`):** Raw operational CSVs (`accounts_raw.csv`, `subscriptions_billing_raw.csv`, `product_usage_monthly.csv`, `support_tickets_raw.csv`), cleaned CSVs, `quarantined_billing.csv`, and SQLite database [`saas_analytics.db`](data/saas_analytics.db).
- **ETL & Analysis Scripts (`src/`):**
  - [`00_generate_saas_data.py`](src/00_generate_saas_data.py) — Simulates 2,200 accounts across billing, usage telemetry, and support tickets with realistic flaws.
  - [`01_saas_etl_cleaning.py`](src/01_saas_etl_cleaning.py) — Cleans accounts/invoices/tickets, imputes CAC by `(tier, channel)` median, preserves CSAT non-response flags, and loads SQLite.
  - [`02_churn_unit_economics_eda.py`](src/02_churn_unit_economics_eda.py) — Runs SQL analytics, computes risk scores & cohorts, and plots 4 executive charts.
  - [`03_build_excel_and_dashboard.py`](src/03_build_excel_and_dashboard.py) — Builds the Excel financial model and interactive BI dashboard.
  - [`04_automated_mis_reporting.py`](src/04_automated_mis_reporting.py) — Automates Weekly Support SLA, Finance Collections, Product Adoption & CS Playbook MIS packs.
- **SQL Suite (`sql/`):** [`01_saas_schema.sql`](sql/01_saas_schema.sql), [`02_data_quality_checks.sql`](sql/02_data_quality_checks.sql), [`03_mrr_nrr_churn_analysis.sql`](sql/03_mrr_nrr_churn_analysis.sql).
- **Excel Workbooks:** [`excel/SaaS_KPI_and_Unit_Economics.xlsx`](excel/SaaS_KPI_and_Unit_Economics.xlsx) (5 tabs with live LTV/Payback/NRR formulas) · [`excel/Automated_MIS_Departmental_Pack.xlsx`](excel/Automated_MIS_Departmental_Pack.xlsx) (Weekly SLA, Billing, Product & CS MIS).
- **Interactive BI Dashboard:** [`dashboard/index.html`](dashboard/index.html) (Filterable by Plan Tier, Industry, Onboarding Status).
- **Power BI Desktop Kit (`powerbi/`):** [`PowerQuery_M_Scripts.pq`](powerbi/PowerQuery_M_Scripts.pq) · [`Theme_Executive_SaaS.json`](powerbi/Theme_Executive_SaaS.json) · [`DAX_Measures_and_Data_Model.md`](powerbi/DAX_Measures_and_Data_Model.md) · [`Power_BI_Build_Blueprint.md`](powerbi/Power_BI_Build_Blueprint.md).
- **Notebook, Reports & Presentation:** [`notebooks/01_saas_churn_and_unit_economics.ipynb`](notebooks/01_saas_churn_and_unit_economics.ipynb), [`reports/SaaS_Churn_Executive_Report.md`](reports/SaaS_Churn_Executive_Report.md), [`reports/Automated_MIS_Briefing.md`](reports/Automated_MIS_Briefing.md), [`reports/Executive_Presentation.html`](reports/Executive_Presentation.html), [`reports/Data_Cleaning_Audit_Log.md`](reports/Data_Cleaning_Audit_Log.md).

---

## How to Run Locally

```bash
pip install -r requirements.txt
python src/00_generate_saas_data.py
python src/01_saas_etl_cleaning.py
python src/02_churn_unit_economics_eda.py
python src/03_build_excel_and_dashboard.py
python src/04_automated_mis_reporting.py
```
Then open `dashboard/index.html` or `reports/Executive_Presentation.html` in any browser, or follow [`powerbi/Power_BI_Build_Blueprint.md`](powerbi/Power_BI_Build_Blueprint.md) to build the `.pbix` report in Power BI Desktop.
