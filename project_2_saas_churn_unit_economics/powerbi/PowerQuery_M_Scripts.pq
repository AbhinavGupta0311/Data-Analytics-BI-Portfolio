// ============================================================================
// Project 2: CloudPulse B2B SaaS Churn & Unit Economics
// Power Query (M) Scripts — Copy each block into Power BI Desktop:
// Home -> Get Data -> Blank Query -> Advanced Editor
//
// SETUP TIP: First create a Power Query Parameter named `pDataFolder`
// (Home -> Manage Parameters -> New Parameter, Type: Text) pointing to:
// <your-local-path>\project_2_saas_churn_unit_economics\data\cleaned
// ============================================================================

// --- 1. Query: dim_accounts ---
let
    Source = Csv.Document(File.Contents(pDataFolder & "\dim_accounts.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedTypes = Table.TransformColumnTypes(PromotedHeaders, {
        {"account_id", type text},
        {"company_name", type text},
        {"signup_date", type date},
        {"plan_tier", type text},
        {"industry", type text},
        {"acquisition_channel", type text},
        {"country", type text},
        {"licensed_seats", Int64.Type},
        {"cac_usd", type number},
        {"onboarding_completed", Int64.Type}
    })
in
    ChangedTypes

// --- 2. Query: fact_billing_monthly ---
let
    Source = Csv.Document(File.Contents(pDataFolder & "\fact_billing_monthly.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedTypes = Table.TransformColumnTypes(PromotedHeaders, {
        {"invoice_id", type text},
        {"account_id", type text},
        {"billing_month", type text},
        {"invoice_date", type date},
        {"plan_tier", type text},
        {"prev_mrr_usd", type number},
        {"mrr_usd", type number},
        {"mrr_delta_usd", type number},
        {"movement_type", type text},
        {"discount_pct", type number},
        {"billed_amount_usd", type number},
        {"payment_status", type text}
    })
in
    ChangedTypes

// --- 3. Query: fact_usage_monthly ---
let
    Source = Csv.Document(File.Contents(pDataFolder & "\fact_usage_monthly.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedTypes = Table.TransformColumnTypes(PromotedHeaders, {
        {"account_id", type text},
        {"usage_month", type text},
        {"licensed_seats", Int64.Type},
        {"active_seats", Int64.Type},
        {"seat_utilization_pct", type number},
        {"monthly_logins", Int64.Type},
        {"reports_exported", Int64.Type},
        {"api_calls", Int64.Type}
    })
in
    ChangedTypes

// --- 4. Query: fact_support_tickets ---
let
    Source = Csv.Document(File.Contents(pDataFolder & "\fact_support_tickets.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedTypes = Table.TransformColumnTypes(PromotedHeaders, {
        {"ticket_id", type text},
        {"account_id", type text},
        {"created_date", type date},
        {"priority", type text},
        {"category", type text},
        {"first_response_hrs", type number},
        {"resolution_hrs", type number},
        {"sla_breached", Int64.Type},
        {"csat_score", type number},
        {"csat_responded", Int64.Type}
    })
in
    ChangedTypes

// --- 5. Query: account_risk_watchlist ---
let
    Source = Csv.Document(File.Contents(pDataFolder & "\account_risk_watchlist.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedTypes = Table.TransformColumnTypes(PromotedHeaders, {
        {"account_id", type text},
        {"company_name", type text},
        {"plan_tier", type text},
        {"industry", type text},
        {"latest_mrr", type number},
        {"at_risk_arr", type number},
        {"onboarding_completed", Int64.Type},
        {"avg_seat_utilization", type number},
        {"sla_breaches", Int64.Type},
        {"churn_risk_score", Int64.Type},
        {"risk_tier", type text}
    })
in
    ChangedTypes
