# Power BI Desktop Build Blueprint — NovaCart Retail Intelligence

Follow this 5-minute guide to assemble `NovaCart_Retail.pbix` in Power BI Desktop using the pre-built **Power Query M scripts**, **JSON Theme**, and **DAX Measures**.

---

## Step 1: Load Data via Power Query Parameter (2 Minutes)
1. Open **Power BI Desktop** → **Home → Transform data → Manage Parameters → New Parameter**.
   - **Name:** `pDataFolder` | **Type:** `Text`
   - **Current Value:** `<your-local-repo-path>\project_1_retail_revenue_intelligence\data\cleaned`
2. In Power Query Editor, create 5 blank queries (**New Source → Blank Query → Advanced Editor**) and paste each section from [`PowerQuery_M_Scripts.pq`](PowerQuery_M_Scripts.pq):
   - `fact_orders`
   - `dim_customers`
   - `dim_products`
   - `fact_monthly_targets`
   - `dim_calendar`
3. Click **Close & Apply**.

## Step 2: Configure Star-Schema Relationships
Open **Model View** and verify these active `1:*` relationships (Single cross-filter direction):
- `dim_customers[customer_id]` → `fact_orders[customer_id]`
- `dim_products[product_id]` → `fact_orders[product_id]`
- `dim_calendar[Date]` → `fact_orders[order_date]`
- `dim_calendar[Date]` → `fact_monthly_targets[month_start]`

Mark `dim_calendar` as Date Table (**Table tools → Mark as date table → `Date`**).

## Step 3: Apply Executive Theme & Create DAX Measures
1. Go to **View → Themes → Browse for themes** and select [`Theme_Executive_Retail.json`](Theme_Executive_Retail.json).
2. Create a `_Measures` table (**Home → Enter Data** → name it `_Measures`) and paste all DAX formulas from [`DAX_Measures_and_Data_Model.md`](DAX_Measures_and_Data_Model.md).

---

## Step 4: Page-by-Page Visual Layout

### Page 1: Executive Revenue & Target Overview
- **Top Slicer Bar (Horizontal Tile Slicers):**
  - `dim_calendar[Year]`, `dim_customers[region]`, `fact_orders[sales_channel]`, `dim_products[category]`
- **Row 1 — 6 KPI Cards:**
  - `[Net Revenue]`, `[Target Attainment %]`, `[Gross Margin %]`, `[Net Profit]`, `[Average Order Value]`, `[Return Rate %]`
- **Row 2 Left — Line and Stacked Column Chart (`Monthly Revenue vs. Target`):**
  - X-axis: `dim_calendar[YearMonth]` (Sort by `dim_calendar[Date]`)
  - Column Y-axis: `[Net Revenue]`
  - Line Y-axis: `[Revenue Target]`, `[Net Profit]`
- **Row 2 Right — Clustered Bar Chart (`Channel Revenue & Net Margin`):**
  - Y-axis: `fact_orders[sales_channel]`
  - X-axis: `[Net Revenue]`, `[Net Profit]`
  - Tooltips: `[Net Margin %]`, `[Return Rate %]`

### Page 2: Margin Leaks & Return Diagnostics
- **Left — Scatter Chart (`Category Margin vs. Return Risk`):**
  - Values: `dim_products[sub_category]` | Legend: `dim_products[category]`
  - X-axis: `[Return Rate %]` | Y-axis: `[Net Margin %]` | Size: `[Net Revenue]`
- **Right — Matrix (`Regional Target Attainment`):**
  - Rows: `dim_customers[region]`
  - Values: `[Total Orders]`, `[Net Revenue]`, `[Revenue Target]`, `[Target Variance ($)]`, `[Target Attainment %]`, `[Return Rate %]`
  - Apply conditional formatting (Data bars on `[Net Revenue]`, Background color scale on `[Return Rate %]`).

---

## Step 5: Save & Publish for GitHub
1. Save your workbook as `powerbi/NovaCart_Retail.pbix`.
2. Export screenshots (`File → Export → PDF` or Snipping Tool) into `assets/screenshots/` so GitHub visitors see your live Power BI report without needing Power BI Desktop installed!
