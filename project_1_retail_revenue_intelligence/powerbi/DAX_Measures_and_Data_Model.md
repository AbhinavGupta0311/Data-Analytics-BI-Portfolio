# Power BI / Tableau Data Model & DAX Measures Guide — NovaCart Retail

This guide lets any BI developer or recruiter load the cleaned datasets from `data/cleaned/` into **Power BI Desktop** or **Tableau** in under 5 minutes and reproduce the executive KPI dashboard.

## 1. Star-Schema Data Model

Import the following CSVs from `data/cleaned/`:
- **Fact Tables:** `fact_orders.csv`, `fact_monthly_targets.csv`
- **Dimension Tables:** `dim_customers.csv`, `dim_products.csv`, plus a generated `dim_calendar` table.

```mermaid
erDiagram
    dim_customers ||--o{ fact_orders : "customer_id (1:*)"
    dim_products  ||--o{ fact_orders : "product_id (1:*)"
    dim_calendar  ||--o{ fact_orders : "order_date (1:*)"
    dim_calendar  ||--o{ fact_monthly_targets : "month_start (1:*)"
```

## 2. Production DAX Measures (Power BI)

```dax
-- Core Financial KPIs
Net Revenue = SUM(fact_orders[net_revenue])

Gross Profit = SUM(fact_orders[gross_profit])

Net Profit = SUM(fact_orders[net_profit])

Gross Margin % = DIVIDE([Gross Profit], [Net Revenue], 0)

Net Margin % = DIVIDE([Net Profit], [Net Revenue], 0)

-- Order & Return KPIs
Total Orders = COUNTROWS(fact_orders)

Completed Orders = CALCULATE(COUNTROWS(fact_orders), fact_orders[is_returned] = 0)

Returned Orders = CALCULATE(COUNTROWS(fact_orders), fact_orders[is_returned] = 1)

Return Rate % = DIVIDE([Returned Orders], [Total Orders], 0)

Average Order Value = DIVIDE([Net Revenue], [Completed Orders], 0)

-- Target Attainment & Time Intelligence
Revenue Target = SUM(fact_monthly_targets[revenue_target])

Target Variance ($) = [Net Revenue] - [Revenue Target]

Target Attainment % = DIVIDE([Net Revenue], [Revenue Target], 0)

Net Revenue YoY % =
VAR PrevYearRev = CALCULATE([Net Revenue], SAMEPERIODLASTYEAR(dim_calendar[Date]))
RETURN DIVIDE([Net Revenue] - PrevYearRev, PrevYearRev, BLANK())
```

## 3. Tableau Calculated Fields Equivalent

- **Gross Margin %:** `SUM([gross_profit]) / SUM([net_revenue])`
- **Return Rate %:** `SUM([is_returned]) / COUNT([order_id])`
- **AOV:** `SUM([net_revenue]) / COUNTD(IF [is_returned] = 0 THEN [order_id] END)`
- **Target Variance:** `SUM([net_revenue]) - SUM([revenue_target])`
