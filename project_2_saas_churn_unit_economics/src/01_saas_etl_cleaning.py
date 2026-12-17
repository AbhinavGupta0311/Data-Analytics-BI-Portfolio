"""
ETL & Data Hygiene Pipeline for Project 2:
CloudPulse B2B SaaS Churn, Unit Economics & Product Adoption Intelligence.

Cleans raw messy SaaS operational datasets, documents all transformations,
imputes missing CAC by tier/channel median, preserves CSAT response flags,
quarantines invalid billing records, and loads a SQLite database.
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

COUNTRY_MAP = {
    "usa": "United States",
    "united states": "United States",
    "uk": "United Kingdom",
    "united kingdom": "United Kingdom",
    "de": "Germany",
    "germany": "Germany",
    "canada": "Canada",
    "india": "India",
    "australia": "Australia",
}


def parse_mixed_dates(series: pd.Series) -> pd.Series:
    s = series.astype(str).str.strip()
    parsed = pd.to_datetime(s, format="%Y-%m-%d", errors="coerce")
    mask = parsed.isna()
    if mask.any():
        parsed.loc[mask] = pd.to_datetime(s.loc[mask], format="%d/%m/%Y", errors="coerce")
    return parsed


def clean_accounts(audit: dict) -> pd.DataFrame:
    df = pd.read_csv(RAW_DIR / "accounts_raw.csv")
    raw_rows = len(df)
    dups = int(df.duplicated(subset=["account_id"]).sum())
    df = df.drop_duplicates(subset=["account_id"], keep="first").copy()

    raw_countries = df["country"].astype(str)
    df["country"] = df["country"].astype(str).str.strip().str.lower().map(COUNTRY_MAP).fillna("Other")
    country_fixes = int((df["country"] != raw_countries).sum())

    df["industry"] = df["industry"].astype(str).str.strip().str.title()
    df["industry"] = df["industry"].replace({"Fintech": "FinTech", "Healthtech": "HealthTech", "Edtech": "EdTech", "E-Commerce": "E-Commerce"})

    missing_cac = int(df["cac_usd"].isna().sum())
    grp_medians = df.groupby(["plan_tier", "acquisition_channel"])["cac_usd"].transform("median")
    df["cac_usd"] = np.round(df["cac_usd"].fillna(grp_medians), 2)

    audit["accounts"] = {
        "raw_rows": raw_rows,
        "duplicate_accounts_removed": dups,
        "country_codes_standardized": country_fixes,
        "missing_cac_imputed_by_tier_channel_median": missing_cac,
        "cleaned_rows": len(df),
    }
    return df


def clean_billing(audit: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    df = pd.read_csv(RAW_DIR / "subscriptions_billing_raw.csv", dtype={"mrr_usd": "object"})
    raw_rows = len(df)

    dups = int(df.duplicated(subset=["invoice_id"]).sum())
    df = df.drop_duplicates(subset=["invoice_id"], keep="first").copy()

    curr_mask = df["mrr_usd"].astype(str).str.contains(r"\$", regex=True)
    curr_fixed = int(curr_mask.sum())
    df["mrr_usd"] = df["mrr_usd"].astype(str).str.replace("$", "", regex=False).str.strip().astype(float)

    df["invoice_date"] = parse_mixed_dates(df["invoice_date"]).dt.strftime("%Y-%m-%d")

    invalid_mask = (df["mrr_usd"] < 0) | (df["invoice_date"].isna())
    quarantined = df.loc[invalid_mask].copy()
    quarantined["quarantine_reason"] = np.where(df.loc[invalid_mask, "mrr_usd"] < 0, "Negative MRR glitch", "Invalid date")
    df = df.loc[~invalid_mask].copy()

    df["mrr_delta_usd"] = np.round(df["mrr_usd"] - df["prev_mrr_usd"], 2)
    df["billed_amount_usd"] = np.round(df["mrr_usd"] * (1.0 - df["discount_pct"]), 2)

    audit["billing"] = {
        "raw_rows": raw_rows,
        "duplicate_invoices_removed": dups,
        "currency_strings_parsed": curr_fixed,
        "quarantined_negative_mrr_rows": len(quarantined),
        "cleaned_rows": len(df),
    }
    return df, quarantined


def clean_tickets(audit: dict) -> pd.DataFrame:
    df = pd.read_csv(RAW_DIR / "support_tickets_raw.csv")
    raw_rows = len(df)

    df["priority"] = df["priority"].astype(str).str.strip().str.title()
    outlier_mask = df["first_response_hrs"] > 200
    outliers = int(outlier_mask.sum())
    med_resp = df.loc[~outlier_mask].groupby("priority")["first_response_hrs"].transform("median")
    df.loc[outlier_mask, "first_response_hrs"] = med_resp.reindex(df.index).fillna(df.loc[~outlier_mask, "first_response_hrs"].median()).loc[outlier_mask]
    df["first_response_hrs"] = np.round(df["first_response_hrs"], 2)

    df["csat_responded"] = (~df["csat_score"].isna()).astype(int)
    missing_csat = int(df["csat_score"].isna().sum())

    audit["tickets"] = {
        "raw_rows": raw_rows,
        "response_time_outliers_winsorized": outliers,
        "csat_non_respondents_flagged_not_imputed": missing_csat,
        "cleaned_rows": len(df),
    }
    return df


def load_sqlite(accounts: pd.DataFrame, billing: pd.DataFrame, usage: pd.DataFrame, tickets: pd.DataFrame) -> None:
    db_path = BASE_DIR / "data" / "saas_analytics.db"
    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(db_path)
    try:
        accounts.to_sql("dim_accounts", conn, if_exists="replace", index=False)
        billing.to_sql("fact_billing_monthly", conn, if_exists="replace", index=False)
        usage.to_sql("fact_usage_monthly", conn, if_exists="replace", index=False)
        tickets.to_sql("fact_support_tickets", conn, if_exists="replace", index=False)
        schema_sql = (SQL_DIR / "01_saas_schema.sql").read_text(encoding="utf-8")
        conn.executescript(schema_sql)
        conn.commit()
    finally:
        conn.close()


def write_audit_md(audit: dict) -> None:
    md = f"""# Data Cleaning & Quality Audit Log — CloudPulse SaaS

## 1. Accounts (`dim_accounts`)
- **Raw rows:** {audit['accounts']['raw_rows']:,}
- **Duplicate accounts removed:** {audit['accounts']['duplicate_accounts_removed']:,}
- **Country codes standardized (`USA`→`United States`, `UK`→`United Kingdom`, `DE`→`Germany`):** {audit['accounts']['country_codes_standardized']:,}
- **Missing `cac_usd` imputed via `(plan_tier, acquisition_channel)` median:** {audit['accounts']['missing_cac_imputed_by_tier_channel_median']:,}
- **Cleaned rows:** {audit['accounts']['cleaned_rows']:,}

## 2. Subscriptions & Billing (`fact_billing_monthly`)
- **Raw rows:** {audit['billing']['raw_rows']:,}
- **Duplicate invoices removed:** {audit['billing']['duplicate_invoices_removed']:,}
- **Currency symbols (`$`) stripped from `mrr_usd`:** {audit['billing']['currency_strings_parsed']:,}
- **Quarantined negative MRR glitches (`data/cleaned/quarantined_billing.csv`):** {audit['billing']['quarantined_negative_mrr_rows']:,}
- **Cleaned rows:** {audit['billing']['cleaned_rows']:,}

## 3. Support Tickets (`fact_support_tickets`)
- **Raw rows:** {audit['tickets']['raw_rows']:,}
- **Extreme `first_response_hrs` logging outliers (`>200h`) winsorized to priority median:** {audit['tickets']['response_time_outliers_winsorized']:,}
- **Missing `csat_score` preserved as `NULL` with `csat_responded = 0` flag (prevents artificial score distortion):** {audit['tickets']['csat_non_respondents_flagged_not_imputed']:,}
- **Cleaned rows:** {audit['tickets']['cleaned_rows']:,}
"""
    (REPORTS_DIR / "Data_Cleaning_Audit_Log.md").write_text(md, encoding="utf-8")


def main() -> None:
    audit: dict = {}
    accounts = clean_accounts(audit)
    billing, quarantined = clean_billing(audit)
    usage = pd.read_csv(RAW_DIR / "product_usage_monthly.csv")
    tickets = clean_tickets(audit)

    accounts.to_csv(CLEAN_DIR / "dim_accounts.csv", index=False)
    billing.to_csv(CLEAN_DIR / "fact_billing_monthly.csv", index=False)
    usage.to_csv(CLEAN_DIR / "fact_usage_monthly.csv", index=False)
    tickets.to_csv(CLEAN_DIR / "fact_support_tickets.csv", index=False)
    quarantined.to_csv(CLEAN_DIR / "quarantined_billing.csv", index=False)

    (CLEAN_DIR / "saas_cleaning_audit_log.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    write_audit_md(audit)
    load_sqlite(accounts, billing, usage, tickets)

    print("SaaS ETL complete.")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
