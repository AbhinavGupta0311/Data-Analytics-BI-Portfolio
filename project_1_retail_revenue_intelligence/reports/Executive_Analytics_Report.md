# Executive Analytics Report — NovaCart Omnichannel Retail Intelligence

**Reporting Period:** January 2025 – November 2026 | **Dataset Scope:** 12,378 Cleaned Orders, 2,400 Customers, 120 SKUs  
**Prepared By:** Data Analytics Portfolio Project | **Tools:** Python (Pandas, NumPy), SQLite SQL, Excel, Interactive BI Dashboard

---

## 1. Executive Summary

Across 23 months of omnichannel operations, NovaCart generated **\$2,046,976.19 in net revenue**, **\$742,468.13 in gross profit (36.27% gross margin)**, and **\$584,990.16 in net profit (28.58% net margin)** across **11,529 completed orders** (AOV **\$177.55**). While revenue scaled sharply in 2026 (**\$1,351,903.30 YTD** vs. **\$609,353.75** in Jan–Nov 2025), overall target attainment stood at **76.63%** against the **\$2,671,116.00** cumulative target, and net margin compressed from **29.38%** (2025 YTD) to **28.08%** (2026 YTD).

Three structural drivers explain the margin drag and return leakage:
1. **Marketplace Channel Margin Erosion:** Marketplace delivers **13.99% net margin** (vs. **31.98%** on Mobile App and **31.52%** on Web) due to 10% channel commissions, heavier discounting, and a **10.76% return rate** (nearly double Web's **5.89%**).
2. **Electronics Category Return Crisis:** Electronics accounts for **\$816,609.33** (39.9% of net revenue) yet yields only **17.32% net margin** because of an **11.54% return rate**—more than double Accessories (**4.96%**).
3. **Last-Mile Delivery Delay Multiplier:** Orders delivered in **≥ 8 days** suffer a **12.78% return rate** versus **6.43%** for standard deliveries (`< 8 days`), disproportionately impacting Latin America (**9.38%** average return rate, **70.07%** target attainment).

---

## 2. Data Hygiene & Governance Summary

Prior to analysis, `src/01_data_cleaning_etl.py` audited and cleaned raw operational extracts (`reports/Data_Cleaning_Audit_Log.md`):
- **Orders (`12,575` raw → `12,378` clean):** Removed `75` duplicate `order_id` records, parsed `180` currency-formatted prices (`$`), unified mixed `YYYY-MM-DD`, `DD/MM/YYYY`, and `MM-DD-YYYY` dates, winsorized `18` `999`-day delivery outliers to regional medians, and quarantined `122` invalid rows (`65` missing `customer_id`, `35` non-positive quantities, `22` non-positive prices).
- **Customers (`2,428` raw → `2,400` clean):** Removed `28` duplicates, standardized `70` regional abbreviations (`NA`, `EU`, `APAC`, `LATAM`), and imputed `20` missing segments.
- **Post-ETL SQL Verification:** All `7` integrity assertions in `sql/02_data_quality_checks.sql` passed with `0` issues.

---

## 3. Channel, Regional & Category KPI Breakdown

| Dimension | Segment | Orders | Net Revenue | Net Profit | Net Margin % | Return Rate % |
|---|---|---:|---:|---:|---:|---:|
| **Channel** | Web | 5,640 | \$963,185.05 | \$303,641.80 | 31.52% | 5.89% |
| **Channel** | Mobile App | 4,257 | \$721,158.01 | \$230,609.01 | 31.98% | 5.87% |
| **Channel** | Marketplace | 2,481 | \$362,633.13 | \$50,739.35 | 13.99% | 10.76% |
| **Category** | Beauty & Personal Care | 2,490 | \$195,302.64 | \$84,060.38 | 43.04% | 6.02% |
| **Category** | Apparel | 2,504 | \$363,609.61 | \$144,509.87 | 39.74% | 6.07% |
| **Category** | Accessories | 2,458 | \$175,590.81 | \$66,136.44 | 37.67% | 4.96% |
| **Category** | Home & Living | 2,500 | \$495,863.80 | \$148,836.94 | 30.02% | 5.80% |
| **Category** | Electronics | 2,426 | \$816,609.33 | \$141,446.53 | 17.32% | 11.54% |

---

## 4. Customer Value Concentration (RFM & Cohorts)

Using SQL `NTILE(4)` and Pandas quantile scoring across `2,355` active buyers (`93.59%` repeat purchase rate over the 23-month window):
- **Champions (`594` customers | 25.2% of buyers):** Generate **\$890,877.88** (**43.5%** of net revenue) with an average LTV of **\$1,499.79** and **7.76** orders.
- **Loyal Customers (`557` customers):** Contribute **\$576,960.21** (**28.2%** of revenue; average LTV **\$1,035.84**).
- **At Risk (`305` customers) & Hibernating (`453` customers):** Represent **\$339,935.98** in historical revenue requiring automated win-back campaigns before churn locks in.

---

## 5. Strategic Recommendations & Quantified Impact

1. **Shift Electronics Promotion Mix from Marketplace to Mobile App/Web:** Reducing Marketplace share of Electronics by 25% and capping Electronics discounting at 15% recovers an estimated **\$35,000–\$48,000** in annual net profit.
2. **Optimize Latin America Carrier SLAs (`< 8 days`):** Bringing slow deliveries (`≥ 8 days`) down to the standard return baseline (**6.43%**) eliminates ~50% of delay-driven returns and improves regional target attainment.
3. **Launch VIP Retention & At-Risk Win-Back Flows:** Prioritize the **305 At-Risk** customers (avg recency **132.5 days**, avg LTV **\$505.55**) with targeted Mobile App loyalty incentives (our highest-margin channel at **31.98%**).
