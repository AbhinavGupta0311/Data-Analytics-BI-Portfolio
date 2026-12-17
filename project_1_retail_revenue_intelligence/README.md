# Project 1: NovaCart Omnichannel Retail & Customer Revenue Intelligence

An end-to-end **Business Intelligence & Data Analytics** portfolio project demonstrating raw data cleaning, relational SQL star-schema modeling, Python (Pandas & NumPy) exploratory analysis, RFM & cohort retention modeling, formula-driven Excel KPI reporting, and an interactive Power BI-style dashboard.

---

## Business Problem & Key Findings

NovaCart Retail saw top-line revenue double in 2026 (**\$1,351,903 YTD** vs. **\$609,354** in Jan–Nov 2025), yet blended net margin slipped from **29.38%** to **28.08%** and cumulative revenue reached **76.63%** of target (**\$2.05M** vs. **\$2.67M**).

| KPI Metric | Value | Business Insight |
|---|---|---|
| **Total Net Revenue** | **\$2,046,976.19** | Across 12,378 cleaned orders (`11,529` completed) |
| **Gross Profit / Margin** | **\$742,468.13 (36.27%)** | Strongest in Beauty (**43.04%** net margin) & Apparel (**39.74%**) |
| **Net Profit / Margin** | **\$584,990.16 (28.58%)** | Marketplace yields **13.99%** vs. Mobile App **31.98%** & Web **31.52%** |
| **Average Order Value (AOV)** | **\$177.55** | 2,355 active buyers (`93.59%` multi-order buyers) |
| **Return Rate** | **6.86%** | Electronics (**11.54%**) & slow delivery ≥8d (**12.78%** vs **6.43%**) |
| **Top RFM Segment** | **Champions (594 buyers)** | **\$890,877.88** (**43.5%** of revenue; avg LTV **\$1,499.79**) |

---

## Visual Insights

### Monthly Revenue vs. Target & Net Profit
![Monthly Revenue vs Target](assets/charts/01_monthly_revenue_vs_target.png)

### Channel Margin Erosion & Category Return Risk
![Channel and Category Margins](assets/charts/02_channel_and_category_margins.png)

### RFM Customer Segments & 2025 Cohort Retention
![RFM Segments](assets/charts/03_rfm_customer_segments.png)
![Cohort Retention Heatmap](assets/charts/04_cohort_retention_heatmap.png)

---

## Project Architecture & Deliverables

- **Raw & Cleaned Data (`data/`):** Messy operational CSVs (`orders_raw.csv`, `customers_raw.csv`, `products_raw.csv`, `monthly_kpi_targets.csv`), cleaned star-schema CSVs, `quarantined_orders.csv`, and SQLite database [`retail_analytics.db`](data/retail_analytics.db).
- **ETL & Analysis Scripts (`src/`):**
  - [`00_generate_raw_data.py`](src/00_generate_raw_data.py) — Generates realistic multi-table data with controlled anomalies.
  - [`01_data_cleaning_etl.py`](src/01_data_cleaning_etl.py) — Deduplicates, parses mixed dates/currencies, quarantines invalid records, winsorizes outliers, and loads SQLite.
  - [`02_eda_rfm_cohort_analysis.py`](src/02_eda_rfm_cohort_analysis.py) — Executes SQL checks, computes RFM & cohort matrices, and plots 4 publication charts.
  - [`03_build_excel_and_dashboard.py`](src/03_build_excel_and_dashboard.py) — Builds the formula-driven Excel workbook and interactive HTML dashboard.
  - [`04_automated_mis_reporting.py`](src/04_automated_mis_reporting.py) — Automates Daily Flash, Weekly WoW, and Departmental MIS reporting with threshold exception alerts.
- **SQL Suite (`sql/`):** [`01_schema_and_views.sql`](sql/01_schema_and_views.sql), [`02_data_quality_checks.sql`](sql/02_data_quality_checks.sql), [`03_kpi_and_cohort_analysis.sql`](sql/03_kpi_and_cohort_analysis.sql) (CTEs, `LAG()`, running totals, `NTILE(4)`, `DENSE_RANK()`).
- **Excel Workbooks:** [`excel/Retail_KPI_Executive_Workbook.xlsx`](excel/Retail_KPI_Executive_Workbook.xlsx) (6 tabs with `SUMIFS`/`AVERAGEIFS`/`IF` formulas) · [`excel/Automated_MIS_Departmental_Pack.xlsx`](excel/Automated_MIS_Departmental_Pack.xlsx) (Daily Flash, Weekly WoW, Finance/Ops & Marketing MIS).
- **Interactive BI Dashboard:** [`dashboard/index.html`](dashboard/index.html) (Filterable by Year, Region, Channel, Category).
- **Power BI Desktop Kit (`powerbi/`):** [`PowerQuery_M_Scripts.pq`](powerbi/PowerQuery_M_Scripts.pq) · [`Theme_Executive_Retail.json`](powerbi/Theme_Executive_Retail.json) · [`DAX_Measures_and_Data_Model.md`](powerbi/DAX_Measures_and_Data_Model.md) · [`Power_BI_Build_Blueprint.md`](powerbi/Power_BI_Build_Blueprint.md).
- **Notebook, Reports & Presentation:** [`notebooks/01_retail_eda_and_rfm.ipynb`](notebooks/01_retail_eda_and_rfm.ipynb), [`reports/Executive_Analytics_Report.md`](reports/Executive_Analytics_Report.md), [`reports/Automated_MIS_Briefing.md`](reports/Automated_MIS_Briefing.md), [`reports/Executive_Presentation.html`](reports/Executive_Presentation.html), [`reports/Data_Cleaning_Audit_Log.md`](reports/Data_Cleaning_Audit_Log.md).

---

## How to Run Locally

```bash
pip install -r requirements.txt
python src/00_generate_raw_data.py
python src/01_data_cleaning_etl.py
python src/02_eda_rfm_cohort_analysis.py
python src/03_build_excel_and_dashboard.py
python src/04_automated_mis_reporting.py
```
Then open `dashboard/index.html` or `reports/Executive_Presentation.html` in any browser, or follow [`powerbi/Power_BI_Build_Blueprint.md`](powerbi/Power_BI_Build_Blueprint.md) to build the `.pbix` report in Power BI Desktop.
