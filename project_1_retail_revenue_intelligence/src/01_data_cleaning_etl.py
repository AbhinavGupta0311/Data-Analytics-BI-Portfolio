"""
ETL & Data Hygiene Pipeline for Project 1:
NovaCart Omnichannel Retail & Customer Revenue Intelligence.

Reads raw messy CSVs, applies deterministic cleaning rules, logs every data
quality transformation, quarantines invalid records, engineers financial KPIs,
and populates both cleaned CSVs and a relational SQLite star-schema database.
"""

import json
import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
CLEAN_DIR = BASE_DIR / "data" / "cleaned"
SQL_DIR = BASE_DIR / "sql"
REPORTS_DIR = BASE_DIR / "reports"

CLEAN_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

REGION_MAP = {
    "north america": "North America",
    "na": "North America",
    "europe": "Europe",
    "eu": "Europe",
    "asia-pacific": "Asia-Pacific",
    "apac": "Asia-Pacific",
    "latin america": "Latin America",
    "latam": "Latin America",
}

CHANNEL_MAP = {
    "web": "Web",
    "mobile app": "Mobile App",
    "marketplace": "Marketplace",
}


def parse_mixed_dates(series: pd.Series) -> pd.Series:
    """Parse YYYY-MM-DD, DD/MM/YYYY, and MM-DD-YYYY formats deterministically."""
    s = series.astype(str).str.strip()
    parsed = pd.to_datetime(s, format="%Y-%m-%d", errors="coerce")
    for fmt in ("%d/%m/%Y", "%m-%d-%Y"):
        mask = parsed.isna()
        if mask.any():
            parsed.loc[mask] = pd.to_datetime(s.loc[mask], format=fmt, errors="coerce")
    return parsed


def clean_products(audit: dict) -> pd.DataFrame:
    df = pd.read_csv(RAW_DIR / "products_raw.csv")
    raw_rows = len(df)
    df["category"] = df["category"].astype(str).str.strip().str.title()
    # Preserve exact ampersand casing
    df["category"] = df["category"].str.replace("Beauty & Personal Care", "Beauty & Personal Care")
    df["sub_category"] = df["sub_category"].astype(str).str.strip()
    df["product_name"] = df["product_name"].astype(str).str.strip()
    df["target_margin_pct"] = np.round((df["list_price"] - df["unit_cost"]) / df["list_price"], 4)

    audit["products"] = {
        "raw_rows": int(raw_rows),
        "cleaned_rows": int(len(df)),
        "category_standardized": int(df["category"].nunique()),
    }
    return df


def clean_customers(audit: dict) -> pd.DataFrame:
    df = pd.read_csv(RAW_DIR / "customers_raw.csv")
    raw_rows = len(df)

    dup_count = int(df.duplicated(subset=["customer_id"]).sum())
    df = df.drop_duplicates(subset=["customer_id"], keep="first").copy()

    df["region_raw"] = df["region"]
    df["region"] = (
        df["region"]
        .astype(str)
        .str.strip()
        .str.lower()
        .map(REGION_MAP)
        .fillna("Other")
    )
    region_fixes = int((df["region"] != df["region_raw"].astype(str)).sum())
    df = df.drop(columns=["region_raw"])

    null_segments = int(df["customer_segment"].isna().sum())
    df["customer_segment"] = df["customer_segment"].fillna("Unspecified").astype(str).str.strip()
    df["signup_date"] = pd.to_datetime(df["signup_date"]).dt.strftime("%Y-%m-%d")

    audit["customers"] = {
        "raw_rows": int(raw_rows),
        "duplicate_ids_removed": dup_count,
        "region_standardizations": region_fixes,
        "missing_segments_imputed": null_segments,
        "cleaned_rows": int(len(df)),
    }
    return df


def clean_orders(products: pd.DataFrame, customers: pd.DataFrame, audit: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    df = pd.read_csv(RAW_DIR / "orders_raw.csv", dtype={"unit_price": "object"})
    raw_rows = len(df)

    # 1. Deduplicate order_id
    dup_orders = int(df.duplicated(subset=["order_id"]).sum())
    df = df.drop_duplicates(subset=["order_id"], keep="first").copy()

    # 2. Parse mixed date strings
    parsed_dates = parse_mixed_dates(df["order_date"])
    invalid_dates = int(parsed_dates.isna().sum())
    df["order_date"] = parsed_dates

    # 3. Clean currency formatting on unit_price
    curr_mask = df["unit_price"].astype(str).str.contains(r"\$", regex=True)
    curr_fixed = int(curr_mask.sum())
    df["unit_price"] = (
        df["unit_price"].astype(str).str.replace("$", "", regex=False).str.strip().astype(float)
    )

    # 4. Standardize categorical fields
    df["sales_channel"] = (
        df["sales_channel"].astype(str).str.strip().str.lower().map(CHANNEL_MAP).fillna("Other")
    )
    df["order_status"] = df["order_status"].astype(str).str.strip().str.title()
    df["region"] = (
        df["region"].astype(str).str.strip().str.lower().map(REGION_MAP).fillna(df["region"])
    )

    # 5. Quarantine invalid business rows (missing customer_id, non-positive qty/price, invalid dates)
    quarantine_reasons = []
    reason_series = pd.Series("", index=df.index)
    for mask, label in [
        (df["customer_id"].isna(), "Missing customer_id"),
        (df["quantity"] <= 0, "Non-positive quantity"),
        (df["unit_price"] <= 0, "Non-positive unit_price"),
        (df["order_date"].isna(), "Unparseable order_date"),
    ]:
        reason_series = np.where(mask, np.where(reason_series == "", label, reason_series + "; " + label), reason_series)
        quarantine_reasons.append((label, int(mask.sum())))

    invalid_mask = reason_series != ""
    quarantined = df.loc[invalid_mask].copy()
    quarantined["quarantine_reason"] = reason_series[invalid_mask]
    df = df.loc[~invalid_mask].copy()

    # 6. Handle extreme delivery_days outliers (> 60 days logging error -> regional median)
    outlier_mask = (df["delivery_days"] < 0) | (df["delivery_days"] > 60)
    outlier_count = int(outlier_mask.sum())
    regional_medians = df.loc[~outlier_mask].groupby("region")["delivery_days"].transform("median")
    overall_median = float(df.loc[~outlier_mask, "delivery_days"].median())
    df.loc[outlier_mask, "delivery_days"] = regional_medians.reindex(df.index).fillna(overall_median).loc[outlier_mask]
    df["delivery_days"] = df["delivery_days"].astype(int)

    # 7. Merge unit_cost from products to compute financial KPIs
    df = df.merge(products[["product_id", "unit_cost", "category"]], on="product_id", how="left")
    df["is_returned"] = (df["order_status"] == "Returned").astype(int)

    df["gross_revenue"] = np.round(df["quantity"] * df["unit_price"], 2)
    df["discount_amount"] = np.round(df["gross_revenue"] * df["discount_pct"], 2)
    # Returned orders generate zero recognized net revenue & incur reverse shipping loss
    df["net_revenue"] = np.where(
        df["is_returned"] == 1, 0.0, np.round(df["gross_revenue"] - df["discount_amount"], 2)
    )
    df["cogs"] = np.where(
        df["is_returned"] == 1, 0.0, np.round(df["quantity"] * df["unit_cost"], 2)
    )
    df["gross_profit"] = np.round(df["net_revenue"] - df["cogs"], 2)
    # Marketplace commission (10%) + shipping cost drag
    df["channel_fee"] = np.where(
        (df["sales_channel"] == "Marketplace") & (df["is_returned"] == 0),
        np.round(df["net_revenue"] * 0.10, 2),
        0.0,
    )
    df["net_profit"] = np.round(df["gross_profit"] - df["shipping_cost"] - df["channel_fee"], 2)

    df["order_month"] = df["order_date"].dt.strftime("%Y-%m")
    df["order_quarter"] = df["order_date"].dt.to_period("Q").astype(str)
    df["order_year"] = df["order_date"].dt.year
    df["order_date"] = df["order_date"].dt.strftime("%Y-%m-%d")

    df = df.drop(columns=["category"])  # Kept normalized in dim_products

    # Referential integrity check against cleaned customers
    valid_custs = set(customers["customer_id"])
    orphan_count = int((~df["customer_id"].isin(valid_custs)).sum())

    audit["orders"] = {
        "raw_rows": int(raw_rows),
        "duplicate_orders_removed": dup_orders,
        "currency_strings_parsed": curr_fixed,
        "invalid_dates_found": invalid_dates,
        "quarantined_rows_total": int(len(quarantined)),
        "quarantine_breakdown": dict(quarantine_reasons),
        "delivery_outliers_winsorized": outlier_count,
        "orphan_customer_fks": orphan_count,
        "cleaned_rows": int(len(df)),
    }
    return df, quarantined


def load_sqlite(
    products: pd.DataFrame,
    customers: pd.DataFrame,
    orders: pd.DataFrame,
    targets: pd.DataFrame,
) -> None:
    db_path = BASE_DIR / "data" / "retail_analytics.db"
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    try:
        schema_sql = (SQL_DIR / "01_schema_and_views.sql").read_text(encoding="utf-8")
        # Create tables first, insert data, then create views/indexes
        products.to_sql("dim_products", conn, if_exists="replace", index=False)
        customers.to_sql("dim_customers", conn, if_exists="replace", index=False)
        orders.to_sql("fact_orders", conn, if_exists="replace", index=False)
        targets.to_sql("fact_monthly_targets", conn, if_exists="replace", index=False)
        conn.executescript(schema_sql)
        conn.commit()
    finally:
        conn.close()


def write_audit_markdown(audit: dict) -> None:
    md = f"""# Data Cleaning & Quality Audit Log — NovaCart Retail

This audit log documents every transformation executed by `src/01_data_cleaning_etl.py` to convert raw operational extracts into an analytics-ready star schema.

## 1. Products (`dim_products`)
- **Raw rows:** {audit['products']['raw_rows']:,}
- **Cleaned rows:** {audit['products']['cleaned_rows']:,}
- **Transformations:** Trimmed trailing whitespace and standardized title casing across {audit['products']['category_standardized']} product categories; computed baseline `target_margin_pct`.

## 2. Customers (`dim_customers`)
- **Raw rows:** {audit['customers']['raw_rows']:,}
- **Duplicate profiles removed:** {audit['customers']['duplicate_ids_removed']:,}
- **Region codes standardized (`NA`→`North America`, `EU`→`Europe`, `APAC`→`Asia-Pacific`, `LATAM`→`Latin America`):** {audit['customers']['region_standardizations']:,}
- **Missing `customer_segment` imputed as `Unspecified`:** {audit['customers']['missing_segments_imputed']:,}
- **Cleaned rows:** {audit['customers']['cleaned_rows']:,}

## 3. Orders (`fact_orders`)
- **Raw rows:** {audit['orders']['raw_rows']:,}
- **Exact duplicate `order_id` rows removed:** {audit['orders']['duplicate_orders_removed']:,}
- **Currency symbols (`$`) stripped from `unit_price`:** {audit['orders']['currency_strings_parsed']:,}
- **Mixed date formats (`YYYY-MM-DD`, `DD/MM/YYYY`, `MM-DD-YYYY`) unified to ISO-8601:** Verified ({audit['orders']['invalid_dates_found']} unparseable).
- **Delivery-time outliers (`> 60` days logging glitch) replaced with regional median:** {audit['orders']['delivery_outliers_winsorized']:,}
- **Quarantined invalid records (saved to `data/cleaned/quarantined_orders.csv`):** {audit['orders']['quarantined_rows_total']:,}
"""
    for reason, cnt in audit["orders"]["quarantine_breakdown"].items():
        md += f"  - {reason}: {cnt:,}\n"
    md += f"""- **Referential integrity check (`customer_id` orphans):** {audit['orders']['orphan_customer_fks']}
- **Final analytics-ready `fact_orders` rows:** {audit['orders']['cleaned_rows']:,}
"""
    (REPORTS_DIR / "Data_Cleaning_Audit_Log.md").write_text(md, encoding="utf-8")


def main() -> None:
    audit: dict = {}
    products = clean_products(audit)
    customers = clean_customers(audit)
    orders, quarantined = clean_orders(products, customers, audit)
    targets = pd.read_csv(RAW_DIR / "monthly_kpi_targets.csv")

    products.to_csv(CLEAN_DIR / "dim_products.csv", index=False)
    customers.to_csv(CLEAN_DIR / "dim_customers.csv", index=False)
    orders.to_csv(CLEAN_DIR / "fact_orders.csv", index=False)
    targets.to_csv(CLEAN_DIR / "fact_monthly_targets.csv", index=False)
    quarantined.to_csv(CLEAN_DIR / "quarantined_orders.csv", index=False)

    (CLEAN_DIR / "data_cleaning_audit_log.json").write_text(
        json.dumps(audit, indent=2), encoding="utf-8"
    )
    write_audit_markdown(audit)
    load_sqlite(products, customers, orders, targets)

    print("ETL completed successfully.")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
