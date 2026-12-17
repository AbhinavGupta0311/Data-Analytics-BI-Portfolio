# Data Analytics, Business Intelligence & MIS Portfolio

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-SQLite%20%7C%20Star%20Schema-0D9488)
![Power BI](https://img.shields.io/badge/Power%20BI-DAX%20%26%20Power%20Query%20M-F59E0B)
![Excel](https://img.shields.io/badge/Excel-Formulas%20%26%20Automated%20MIS-16A34A)
![License](https://img.shields.io/badge/License-MIT-slate)

Two end-to-end **Data Analytics, Business Intelligence & MIS Automation** portfolio projects built by **Abhinav Gupta**, demonstrating raw data hygiene, relational SQL modeling, Python (`Pandas`, `NumPy`) exploratory analysis, formula-driven Excel trackers, Automated Daily/Weekly/Departmental MIS packs, Power BI Desktop build kits, and interactive executive dashboards.

---

## Portfolio Projects Overview

| Project | Domain | Dataset Scale | Key Analytical Techniques | Key Deliverables |
|---|---|---|---|---|
| **[Project 1: NovaCart Retail Revenue Intelligence](project_1_retail_revenue_intelligence/README.md)** | B2C Omnichannel E-Commerce | 12,378 Orders, 2,400 Customers, 120 SKUs, 92 Monthly Targets | Star-schema SQL, RFM Segmentation, Cohort Retention, Target vs. Actual Variance, Margin & Return Diagnostics | [SQL](project_1_retail_revenue_intelligence/sql/03_kpi_and_cohort_analysis.sql) · [Excel KPI](project_1_retail_revenue_intelligence/excel/Retail_KPI_Executive_Workbook.xlsx) · [MIS Pack](project_1_retail_revenue_intelligence/excel/Automated_MIS_Departmental_Pack.xlsx) · [Dashboard](project_1_retail_revenue_intelligence/dashboard/index.html) · [Power BI Kit](project_1_retail_revenue_intelligence/powerbi/Power_BI_Build_Blueprint.md) · [Notebook](project_1_retail_revenue_intelligence/notebooks/01_retail_eda_and_rfm.ipynb) |
| **[Project 2: CloudPulse SaaS Churn & Unit Economics](project_2_saas_churn_unit_economics/README.md)** | B2B SaaS & Product Telemetry | 2,200 Accounts, 23,195 Invoices, 23,213 Usage Logs, 5,090 Tickets | MRR Waterfall, NRR %, LTV:CAC & Payback, Account-Month Churn Hazard, Risk Scoring Watchlist | [SQL](project_2_saas_churn_unit_economics/sql/03_mrr_nrr_churn_analysis.sql) · [Excel KPI](project_2_saas_churn_unit_economics/excel/SaaS_KPI_and_Unit_Economics.xlsx) · [MIS Pack](project_2_saas_churn_unit_economics/excel/Automated_MIS_Departmental_Pack.xlsx) · [Dashboard](project_2_saas_churn_unit_economics/dashboard/index.html) · [Power BI Kit](project_2_saas_churn_unit_economics/powerbi/Power_BI_Build_Blueprint.md) · [Notebook](project_2_saas_churn_unit_economics/notebooks/01_saas_churn_and_unit_economics.ipynb) |

---

## Skills & Responsibilities Coverage Matrix

| Competency Area | Demonstrated Implementation Across Both Projects |
|---|---|
| **Data Collection, Cleaning & Validation** | Automated Python ETL pipelines handling duplicate IDs, mixed date formats (`YYYY-MM-DD`, `DD/MM/YYYY`, `MM-DD-YYYY`), `$` currency strings, negative/zero anomalies, outlier winsorization, record quarantine CSVs, and audit logs. |
| **SQL & Relational Databases** | Normalized SQLite databases (`retail_analytics.db`, `saas_analytics.db`) with indexed schemas, reusable views, `JOIN`s, CTEs, window functions (`LAG`, `DENSE_RANK`, `ROW_NUMBER`, `NTILE`), and automated SQL data-quality assertion scripts. |
| **Microsoft Excel & Automated MIS** | Multi-tab `.xlsx` trackers built with live formulas (`SUM`, `SUMIFS`, `AVERAGEIFS`, `IF`), conditional formatting, native charts, and **Automated Daily/Weekly/Departmental MIS Packs** (`04_automated_mis_reporting.py`) with threshold breach alerts. |
| **Power BI & Interactive Dashboards** | Self-contained interactive HTML BI dashboards with multi-slicer filtering + complete Power BI Desktop Kits (`PowerQuery_M_Scripts.pq`, custom JSON report themes, DAX measures, and visual build blueprints). |
| **Python (`Pandas`, `NumPy`) & EDA** | Modular Python pipelines + executed Jupyter Notebooks (`.ipynb`) with cohort matrices, RFM scoring, unit economics, and survivorship-bias-free churn hazard comparisons. |
| **Testing & CI Automation** | Automated `unittest` verification suite (`tests/test_portfolio_integrity.py`) and GitHub Actions workflow (`.github/workflows/ci.yml`) validating SQL integrity, Excel workbooks, JSON themes, and executed notebooks. |

---

## Quick Start (One-Command Rebuild & Verification)

```bash
pip install -r requirements.txt
python run_all.py
python -m unittest discover -s tests -v
```

---

## Repository Structure

```text
Data_Analysis/
├── .github/workflows/ci.yml    # GitHub Actions CI pipeline
├── .gitignore
├── LICENSE                     # MIT License
├── README.md
├── requirements.txt
├── run_all.py                  # Master end-to-end pipeline runner
├── tests/
│   └── test_portfolio_integrity.py
├── project_1_retail_revenue_intelligence/
│   ├── assets/charts/          # Publication-grade PNG charts
│   ├── dashboard/index.html    # Interactive Power BI-style web dashboard
│   ├── data/                   # raw/, cleaned/ CSVs & retail_analytics.db
│   ├── excel/                  # Executive KPI Workbook & Automated MIS Pack
│   ├── notebooks/              # Executed EDA & RFM Jupyter Notebook
│   ├── powerbi/                # Power Query M scripts, JSON Theme, DAX & Blueprint
│   ├── reports/                # Executive Report, MIS Briefing, Audit Log & Slide Deck
│   ├── sql/                    # Schema views, Data Quality Checks & KPI SQL
│   └── src/                    # Modular Python ETL, EDA & MIS automation scripts
└── project_2_saas_churn_unit_economics/
    ├── assets/charts/
    ├── dashboard/index.html
    ├── data/                   # raw/, cleaned/ CSVs & saas_analytics.db
    ├── excel/                  # SaaS Unit Economics Workbook & Automated MIS Pack
    ├── notebooks/              # Executed SaaS Churn & Cohort Notebook
    ├── powerbi/                # Power Query M scripts, JSON Theme, DAX & Blueprint
    ├── reports/                # Executive Report, MIS Briefing, Audit Log & Slide Deck
    ├── sql/                    # Schema views, Data Quality Checks & MRR Waterfall SQL
    └── src/                    # Modular Python ETL, EDA & MIS automation scripts
```

---

## Author

**Abhinav Gupta** — Data Analyst | Business Intelligence & MIS Reporting  
[LinkedIn](https://www.linkedin.com/in/abhinav-gupta-7b265a277/) · [GitHub](https://github.com/AbhinavGupta0311) · [Email](mailto:abhinavgupta0311@gmail.com)
