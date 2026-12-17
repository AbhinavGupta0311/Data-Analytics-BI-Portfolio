# Power BI / Tableau Data Model & DAX Measures Guide — CloudPulse SaaS

Import the cleaned tables from `data/cleaned/` into **Power BI Desktop** or **Tableau**:
- `dim_accounts.csv`
- `fact_billing_monthly.csv`
- `fact_usage_monthly.csv`
- `fact_support_tickets.csv`

```mermaid
erDiagram
    dim_accounts ||--o{ fact_billing_monthly : "account_id (1:*)"
    dim_accounts ||--o{ fact_usage_monthly : "account_id (1:*)"
    dim_accounts ||--o{ fact_support_tickets : "account_id (1:*)"
```

## Production DAX Measures

```dax
Ending MRR = SUM(fact_billing_monthly[mrr_usd])

Ending ARR = [Ending MRR] * 12

New MRR = CALCULATE(SUM(fact_billing_monthly[mrr_usd]), fact_billing_monthly[movement_type] = "New")

Expansion MRR = CALCULATE(SUM(fact_billing_monthly[mrr_delta_usd]), fact_billing_monthly[movement_type] = "Expansion")

Churned MRR = CALCULATE(SUM(fact_billing_monthly[prev_mrr_usd]), fact_billing_monthly[movement_type] = "Churned")

Net Revenue Retention % =
VAR StartingMRR = CALCULATE(SUM(fact_billing_monthly[prev_mrr_usd]), fact_billing_monthly[movement_type] <> "New")
VAR Contraction = CALCULATE(ABS(SUM(fact_billing_monthly[mrr_delta_usd])), fact_billing_monthly[movement_type] = "Contraction")
RETURN DIVIDE(StartingMRR + [Expansion MRR] - Contraction - [Churned MRR], StartingMRR, 0)

Monthly Logo Churn % =
VAR ChurnedCount = CALCULATE(COUNTROWS(fact_billing_monthly), fact_billing_monthly[movement_type] = "Churned")
RETURN DIVIDE(ChurnedCount, COUNTROWS(fact_billing_monthly), 0)

Implied LTV = DIVIDE(AVERAGE(fact_billing_monthly[mrr_usd]) * 0.82, [Monthly Logo Churn %], 0)
```
