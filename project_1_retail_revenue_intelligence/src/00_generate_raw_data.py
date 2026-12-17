"""
Generate realistic, intentionally messy raw datasets for Project 1:
NovaCart Omnichannel Retail & Customer Revenue Intelligence (2025-2026).

Deliberately injects real-world data quality issues (duplicates, mixed date
formats, currency symbols in numeric columns, casing/whitespace inconsistencies,
negative/invalid values, missing foreign keys, and extreme shipping outliers)
so the ETL cleaning pipeline demonstrates rigorous data hygiene.
"""

from pathlib import Path
import numpy as np
import pandas as pd

SEED = 42
rng = np.random.default_rng(SEED)

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)


def generate_products() -> pd.DataFrame:
    categories = {
        "Electronics": (45, 420, 0.28, 0.36),
        "Home & Living": (25, 210, 0.38, 0.48),
        "Apparel": (18, 125, 0.48, 0.60),
        "Beauty & Personal Care": (12, 85, 0.55, 0.68),
        "Accessories": (10, 75, 0.50, 0.65),
    }
    subcats = {
        "Electronics": ["Audio", "Smart Home", "Wearables", "Peripherals"],
        "Home & Living": ["Kitchen", "Lighting", "Bedding", "Decor"],
        "Apparel": ["Activewear", "Outerwear", "Essentials", "Footwear"],
        "Beauty & Personal Care": ["Skincare", "Haircare", "Fragrance", "Tools"],
        "Accessories": ["Bags", "Watches", "Travel Gear", "Tech Cases"],
    }
    rows = []
    sku_num = 1001
    for cat, (p_min, p_max, m_min, m_max) in categories.items():
        for _ in range(24):
            sub = rng.choice(subcats[cat])
            price = np.round(rng.uniform(p_min, p_max), 2)
            margin = rng.uniform(m_min, m_max)
            cost = np.round(price * (1 - margin), 2)
            rows.append(
                {
                    "product_id": f"SKU-{sku_num}",
                    "product_name": f"{sub} Series {sku_num % 100}",
                    "category": cat,
                    "sub_category": sub,
                    "unit_cost": cost,
                    "list_price": price,
                    "supplier_lead_days": int(rng.integers(3, 18)),
                    "is_active": rng.choice([1, 1, 1, 1, 0]),
                }
            )
            sku_num += 1
    df = pd.DataFrame(rows)
    # Inject messy product formatting
    df.loc[df.sample(6, random_state=SEED).index, "category"] = (
        df.loc[df.sample(6, random_state=SEED).index, "category"].str.lower() + "  "
    )
    return df


def generate_customers() -> pd.DataFrame:
    n_customers = 2400
    regions = ["North America", "Europe", "Asia-Pacific", "Latin America"]
    region_probs = [0.40, 0.28, 0.22, 0.10]
    channels = ["Organic Search", "Paid Social", "Email Referral", "Affiliate", "Direct"]
    channel_probs = [0.30, 0.28, 0.16, 0.14, 0.12]
    segments = ["Consumer", "Small Business", "VIP Member"]
    segment_probs = [0.65, 0.22, 0.13]

    signup_dates = pd.to_datetime("2024-07-01") + pd.to_timedelta(
        rng.integers(0, 880, size=n_customers), unit="D"
    )
    df = pd.DataFrame(
        {
            "customer_id": [f"CUST-{10000 + i}" for i in range(n_customers)],
            "signup_date": signup_dates.strftime("%Y-%m-%d"),
            "region": rng.choice(regions, size=n_customers, p=region_probs),
            "acquisition_channel": rng.choice(channels, size=n_customers, p=channel_probs),
            "customer_segment": rng.choice(segments, size=n_customers, p=segment_probs),
            "acquisition_cost": np.round(rng.uniform(14, 65, size=n_customers), 2),
        }
    )

    # Inject realistic dirtiness: whitespace/case issues, missing segments, 28 duplicate profiles
    dirty_idx = rng.choice(df.index, size=90, replace=False)
    df.loc[dirty_idx[:45], "region"] = " " + df.loc[dirty_idx[:45], "region"].str.lower() + " "
    df.loc[dirty_idx[45:70], "region"] = df.loc[dirty_idx[45:70], "region"].replace(
        {"North America": "NA", "Asia-Pacific": "APAC", "Europe": "EU", "Latin America": "LATAM"}
    )
    df.loc[dirty_idx[70:], "customer_segment"] = np.nan

    dups = df.sample(28, random_state=SEED)
    df = pd.concat([df, dups], ignore_index=True)
    return df


def generate_orders(customers: pd.DataFrame, products: pd.DataFrame) -> pd.DataFrame:
    clean_custs = customers.drop_duplicates(subset=["customer_id"]).copy()
    clean_custs["signup_dt"] = pd.to_datetime(clean_custs["signup_date"])
    clean_custs["clean_region"] = (
        clean_custs["region"]
        .astype(str)
        .str.strip()
        .replace(
            {
                "north america": "North America",
                "na": "North America",
                "NA": "North America",
                "europe": "Europe",
                "eu": "Europe",
                "EU": "Europe",
                "asia-pacific": "Asia-Pacific",
                "apac": "Asia-Pacific",
                "APAC": "Asia-Pacific",
                "latin america": "Latin America",
                "latam": "Latin America",
                "LATAM": "Latin America",
            }
        )
    )
    clean_products = products.copy()
    clean_products["clean_cat"] = clean_products["category"].str.strip().str.title()

    # Weighted customer activity: VIP & early cohorts order more often
    seg_weights = clean_custs["customer_segment"].fillna("Consumer").map(
        {"VIP Member": 2.4, "Small Business": 1.6, "Consumer": 1.0}
    )
    probs = (seg_weights / seg_weights.sum()).values

    n_orders = 12500
    chosen_cust_idx = rng.choice(clean_custs.index, size=n_orders, p=probs)
    chosen_custs = clean_custs.loc[chosen_cust_idx].reset_index(drop=True)
    chosen_prod_idx = rng.choice(clean_products.index, size=n_orders)
    chosen_prods = clean_products.loc[chosen_prod_idx].reset_index(drop=True)

    # Generate order dates between 2025-01-01 and 2026-11-30, respecting signup_dt
    start_date = pd.Timestamp("2025-01-01")
    end_date = pd.Timestamp("2026-11-30")
    total_days = (end_date - start_date).days

    # Add seasonal Q4 surge + 2026 growth trend
    day_offsets = rng.integers(0, total_days + 1, size=n_orders)
    order_dates = start_date + pd.to_timedelta(day_offsets, unit="D")
    # Ensure order_date >= signup_dt
    min_dates = chosen_custs["signup_dt"].clip(lower=start_date)
    order_dates = pd.Series(np.maximum(order_dates.values, min_dates.values))

    sales_channels = rng.choice(["Web", "Mobile App", "Marketplace"], size=n_orders, p=[0.46, 0.34, 0.20])
    qty = rng.choice([1, 1, 1, 2, 2, 3, 4], size=n_orders)

    # Intentional realistic business dynamics:
    # - Marketplace has heavier discounts & higher shipping/commission drag
    # - Electronics in 2026 saw steeper discounting + higher return rate
    # - Latin America & Marketplace have longer delivery times & higher returns
    discount_pct = np.where(
        sales_channels == "Marketplace",
        rng.uniform(0.08, 0.26, size=n_orders),
        rng.uniform(0.00, 0.16, size=n_orders),
    )
    is_2026 = order_dates.dt.year == 2026
    is_elec = chosen_prods["clean_cat"].values == "Electronics"
    discount_pct = np.where(is_2026 & is_elec, discount_pct + 0.06, discount_pct)
    discount_pct = np.round(np.clip(discount_pct, 0, 0.40), 3)

    unit_price = chosen_prods["list_price"].values
    shipping_cost = np.where(
        chosen_custs["clean_region"].values == "Latin America",
        rng.uniform(11, 22, size=n_orders),
        rng.uniform(4.5, 13.5, size=n_orders),
    )
    shipping_cost = np.round(shipping_cost, 2)

    delivery_days = np.where(
        chosen_custs["clean_region"].values == "Latin America",
        rng.integers(5, 14, size=n_orders),
        rng.integers(2, 8, size=n_orders),
    )

    # Return probability driven by Electronics, Marketplace, and slow delivery
    return_prob = (
        0.045
        + np.where(is_elec, 0.055, 0.0)
        + np.where(sales_channels == "Marketplace", 0.04, 0.0)
        + np.where(delivery_days >= 8, 0.05, 0.0)
    )
    is_returned = (rng.random(n_orders) < return_prob).astype(int)

    orders = pd.DataFrame(
        {
            "order_id": [f"ORD-{20250001 + i}" for i in range(n_orders)],
            "order_date": order_dates.dt.strftime("%Y-%m-%d"),
            "customer_id": chosen_custs["customer_id"].values,
            "product_id": chosen_prods["product_id"].values,
            "sales_channel": sales_channels,
            "region": chosen_custs["clean_region"].values,
            "quantity": qty,
            "unit_price": unit_price.astype(object),
            "discount_pct": discount_pct,
            "shipping_cost": shipping_cost,
            "delivery_days": delivery_days,
            "order_status": np.where(is_returned == 1, "Returned", "Completed"),
            "payment_method": rng.choice(
                ["Credit Card", "PayPal", "Apple Pay", "Bank Transfer"],
                size=n_orders,
                p=[0.52, 0.24, 0.16, 0.08],
            ),
        }
    )

    # ---- Inject intentional dirty data for ETL demonstration ----
    # 1. Mixed date formats (DD/MM/YYYY and MM-DD-YYYY)
    fmt_idx = rng.choice(orders.index, size=320, replace=False)
    parsed_sub = pd.to_datetime(orders.loc[fmt_idx, "order_date"])
    orders.loc[fmt_idx[:160], "order_date"] = parsed_sub.iloc[:160].dt.strftime("%d/%m/%Y")
    orders.loc[fmt_idx[160:], "order_date"] = parsed_sub.iloc[160:].dt.strftime("%m-%d-%Y")

    # 2. Currency string formatting in unit_price ("$149.99")
    curr_idx = rng.choice(orders.index, size=180, replace=False)
    orders.loc[curr_idx, "unit_price"] = orders.loc[curr_idx, "unit_price"].apply(lambda x: f"${x:.2f}")

    # 3. Trailing spaces & casing variations in sales_channel & order_status
    messy_ch = rng.choice(orders.index, size=210, replace=False)
    orders.loc[messy_ch[:105], "sales_channel"] = (
        " " + orders.loc[messy_ch[:105], "sales_channel"].str.lower() + " "
    )
    orders.loc[messy_ch[105:], "order_status"] = orders.loc[messy_ch[105:], "order_status"].str.upper()

    # 4. Negative/zero quantities & invalid negative unit prices (system glitch rows)
    bad_qty_idx = rng.choice(orders.index, size=35, replace=False)
    orders.loc[bad_qty_idx[:20], "quantity"] = 0
    orders.loc[bad_qty_idx[20:], "quantity"] = -2

    bad_price_idx = rng.choice(orders.index, size=22, replace=False)
    orders.loc[bad_price_idx, "unit_price"] = -15.0

    # 5. Missing customer_id (guest checkout / tracking drop)
    null_cust_idx = rng.choice(orders.index, size=65, replace=False)
    orders.loc[null_cust_idx, "customer_id"] = np.nan

    # 6. Impossible delivery_days outliers (e.g. 999 days logging error)
    outlier_idx = rng.choice(orders.index, size=18, replace=False)
    orders.loc[outlier_idx, "delivery_days"] = 999

    # 7. Exact & near-duplicate order_id rows (75 duplicates)
    dup_rows = orders.sample(75, random_state=SEED)
    orders = pd.concat([orders, dup_rows], ignore_index=True)

    return orders


def generate_monthly_targets() -> pd.DataFrame:
    months = pd.date_range("2025-01-01", "2026-11-01", freq="MS")
    regions = ["North America", "Europe", "Asia-Pacific", "Latin America"]
    region_base = {
        "North America": 42000,
        "Europe": 29000,
        "Asia-Pacific": 23000,
        "Latin America": 11000,
    }
    rows = []
    for m in months:
        seasonality = 1.25 if m.month in (11, 12) else (1.08 if m.month in (5, 6) else 1.0)
        yoy = 1.12 if m.year == 2026 else 1.0
        for reg in regions:
            rows.append(
                {
                    "target_month": m.strftime("%Y-%m"),
                    "region": reg,
                    "revenue_target": round(region_base[reg] * seasonality * yoy, 2),
                    "gross_margin_target_pct": 0.42,
                    "max_return_rate_pct": 0.08,
                }
            )
    return pd.DataFrame(rows)


def main() -> None:
    products = generate_products()
    customers = generate_customers()
    orders = generate_orders(customers, products)
    targets = generate_monthly_targets()

    products.to_csv(RAW_DIR / "products_raw.csv", index=False)
    customers.to_csv(RAW_DIR / "customers_raw.csv", index=False)
    orders.to_csv(RAW_DIR / "orders_raw.csv", index=False)
    targets.to_csv(RAW_DIR / "monthly_kpi_targets.csv", index=False)

    print(
        f"Generated raw data in {RAW_DIR}: "
        f"products={len(products)}, customers={len(customers)}, "
        f"orders={len(orders)}, targets={len(targets)}"
    )


if __name__ == "__main__":
    main()
