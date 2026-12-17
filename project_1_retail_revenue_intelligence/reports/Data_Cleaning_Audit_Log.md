# Data Cleaning & Quality Audit Log — NovaCart Retail

This audit log documents every transformation executed by `src/01_data_cleaning_etl.py` to convert raw operational extracts into an analytics-ready star schema.

## 1. Products (`dim_products`)
- **Raw rows:** 120
- **Cleaned rows:** 120
- **Transformations:** Trimmed trailing whitespace and standardized title casing across 5 product categories; computed baseline `target_margin_pct`.

## 2. Customers (`dim_customers`)
- **Raw rows:** 2,428
- **Duplicate profiles removed:** 28
- **Region codes standardized (`NA`→`North America`, `EU`→`Europe`, `APAC`→`Asia-Pacific`, `LATAM`→`Latin America`):** 70
- **Missing `customer_segment` imputed as `Unspecified`:** 20
- **Cleaned rows:** 2,400

## 3. Orders (`fact_orders`)
- **Raw rows:** 12,575
- **Exact duplicate `order_id` rows removed:** 75
- **Currency symbols (`$`) stripped from `unit_price`:** 180
- **Mixed date formats (`YYYY-MM-DD`, `DD/MM/YYYY`, `MM-DD-YYYY`) unified to ISO-8601:** Verified (0 unparseable).
- **Delivery-time outliers (`> 60` days logging glitch) replaced with regional median:** 18
- **Quarantined invalid records (saved to `data/cleaned/quarantined_orders.csv`):** 122
  - Missing customer_id: 65
  - Non-positive quantity: 35
  - Non-positive unit_price: 22
  - Unparseable order_date: 0
- **Referential integrity check (`customer_id` orphans):** 0
- **Final analytics-ready `fact_orders` rows:** 12,378
