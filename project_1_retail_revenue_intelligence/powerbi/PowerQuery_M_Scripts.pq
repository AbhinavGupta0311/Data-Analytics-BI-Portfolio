// ============================================================================
// Project 1: NovaCart Retail Revenue Intelligence
// Power Query (M) Scripts — Copy each block into Power BI Desktop:
// Home -> Get Data -> Blank Query -> Advanced Editor
//
// SETUP TIP: First create a Power Query Parameter named `pDataFolder`
// (Home -> Manage Parameters -> New Parameter, Type: Text) pointing to:
// <your-local-path>\project_1_retail_revenue_intelligence\data\cleaned
// ============================================================================

// --- 1. Query: fact_orders ---
let
    Source = Csv.Document(File.Contents(pDataFolder & "\fact_orders.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedTypes = Table.TransformColumnTypes(PromotedHeaders, {
        {"order_id", type text},
        {"order_date", type date},
        {"customer_id", type text},
        {"product_id", type text},
        {"sales_channel", type text},
        {"region", type text},
        {"quantity", Int64.Type},
        {"unit_price", type number},
        {"discount_pct", type number},
        {"shipping_cost", type number},
        {"delivery_days", Int64.Type},
        {"order_status", type text},
        {"payment_method", type text},
        {"unit_cost", type number},
        {"is_returned", Int64.Type},
        {"gross_revenue", type number},
        {"discount_amount", type number},
        {"net_revenue", type number},
        {"cogs", type number},
        {"gross_profit", type number},
        {"channel_fee", type number},
        {"net_profit", type number},
        {"order_month", type text},
        {"order_quarter", type text},
        {"order_year", Int64.Type}
    })
in
    ChangedTypes

// --- 2. Query: dim_customers ---
let
    Source = Csv.Document(File.Contents(pDataFolder & "\dim_customers.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedTypes = Table.TransformColumnTypes(PromotedHeaders, {
        {"customer_id", type text},
        {"signup_date", type date},
        {"region", type text},
        {"acquisition_channel", type text},
        {"customer_segment", type text},
        {"acquisition_cost", type number}
    })
in
    ChangedTypes

// --- 3. Query: dim_products ---
let
    Source = Csv.Document(File.Contents(pDataFolder & "\dim_products.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedTypes = Table.TransformColumnTypes(PromotedHeaders, {
        {"product_id", type text},
        {"product_name", type text},
        {"category", type text},
        {"sub_category", type text},
        {"unit_cost", type number},
        {"list_price", type number},
        {"supplier_lead_days", Int64.Type},
        {"is_active", Int64.Type},
        {"target_margin_pct", type number}
    })
in
    ChangedTypes

// --- 4. Query: fact_monthly_targets ---
let
    Source = Csv.Document(File.Contents(pDataFolder & "\fact_monthly_targets.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedTypes = Table.TransformColumnTypes(PromotedHeaders, {
        {"target_month", type text},
        {"region", type text},
        {"revenue_target", type number},
        {"gross_margin_target_pct", type number},
        {"max_return_rate_pct", type number}
    }),
    AddedMonthDate = Table.AddColumn(ChangedTypes, "month_start", each Date.FromText([target_month] & "-01"), type date)
in
    AddedMonthDate

// --- 5. Query: dim_calendar (Generated Date Table) ---
let
    StartDate = #date(2025, 1, 1),
    EndDate = #date(2026, 12, 31),
    DayCount = Duration.Days(EndDate - StartDate) + 1,
    DateList = List.Dates(StartDate, DayCount, #duration(1, 0, 0, 0)),
    ToTable = Table.FromList(DateList, Splitter.SplitByNothing(), {"Date"}, null, ExtraValues.Error),
    ChangedType = Table.TransformColumnTypes(ToTable, {{"Date", type date}}),
    AddYear = Table.AddColumn(ChangedType, "Year", each Date.Year([Date]), Int64.Type),
    AddQuarter = Table.AddColumn(AddYear, "Quarter", each "Q" & Text.From(Date.QuarterOfYear([Date])), type text),
    AddMonthNum = Table.AddColumn(AddQuarter, "MonthNum", each Date.Month([Date]), Int64.Type),
    AddMonth = Table.AddColumn(AddMonthNum, "YearMonth", each Date.ToText([Date], "yyyy-MM"), type text),
    AddMonthName = Table.AddColumn(AddMonth, "MonthName", each Date.ToText([Date], "MMM yyyy"), type text)
in
    AddMonthName
