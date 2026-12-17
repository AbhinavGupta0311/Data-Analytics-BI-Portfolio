"""
Exploratory Data Analysis, SQL Analytics, RFM Segmentation & Cohort Retention
for Project 1: NovaCart Omnichannel Retail & Customer Revenue Intelligence.

Outputs:
- Analytical CSV exports in data/cleaned/
- Publication-grade charts in assets/charts/
- Structured summary metrics in data/cleaned/eda_summary.json
"""

import json
import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "retail_analytics.db"
SQL_DIR = BASE_DIR / "sql"
CLEAN_DIR = BASE_DIR / "data" / "cleaned"
CHART_DIR = BASE_DIR / "assets" / "charts"
CHART_DIR.mkdir(parents=True, exist_ok=True)

PALETTE = {
    "navy": "#0F172A",
    "blue": "#2563EB",
    "teal": "#0D9488",
    "amber": "#D97706",
    "rose": "#E11D48",
    "slate": "#64748B",
    "light_bg": "#F8FAFC",
    "grid": "#E2E8F0",
}

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.edgecolor": "#CBD5E1",
    "axes.linewidth": 0.8,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "text.parse_math": False,
})


def run_sql_checks(conn: sqlite3.Connection) -> pd.DataFrame:
    sql_text = (SQL_DIR / "02_data_quality_checks.sql").read_text(encoding="utf-8")
    non_comment_lines = [ln for ln in sql_text.splitlines() if not ln.strip().startswith("--")]
    cleaned_sql = "\n".join(non_comment_lines)
    statements = [s.strip() for s in cleaned_sql.split(";") if s.strip()]
    frames = [pd.read_sql_query(stmt, conn) for stmt in statements]
    qc_df = pd.concat(frames, ignore_index=True)
    assert (qc_df["issue_count"] == 0).all(), f"Data quality check failed:\n{qc_df}"
    return qc_df


def compute_cohort_retention(orders: pd.DataFrame) -> pd.DataFrame:
    valid = orders.loc[orders["is_returned"] == 0].copy()
    valid["order_period"] = pd.to_datetime(valid["order_date"]).dt.to_period("M")
    first_purchase = valid.groupby("customer_id")["order_period"].min().rename("cohort_month")
    valid = valid.merge(first_purchase, on="customer_id")
    valid["cohort_index"] = (valid["order_period"] - valid["cohort_month"]).apply(lambda x: x.n)

    cohort_counts = (
        valid.groupby(["cohort_month", "cohort_index"])["customer_id"]
        .nunique()
        .unstack(fill_value=0)
    )
    cohort_sizes = cohort_counts[0]
    retention = cohort_counts.divide(cohort_sizes, axis=0)
    retention.index = retention.index.astype(str)
    # Keep first 12 cohorts (2025-01 to 2025-12) and months 0..11 for clean heatmap
    cols = [c for c in range(12) if c in retention.columns]
    retention_trimmed = retention.loc[retention.index <= "2025-12", cols].round(4)
    return retention_trimmed


def compute_rfm(orders: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    valid = orders.loc[orders["is_returned"] == 0].copy()
    valid["order_dt"] = pd.to_datetime(valid["order_date"])
    snapshot_date = valid["order_dt"].max() + pd.Timedelta(days=1)

    rfm = (
        valid.groupby("customer_id")
        .agg(
            recency_days=("order_dt", lambda s: int((snapshot_date - s.max()).days)),
            frequency=("order_id", "count"),
            monetary=("net_revenue", "sum"),
            total_net_profit=("net_profit", "sum"),
        )
        .reset_index()
    )

    rfm["r_score"] = pd.qcut(rfm["recency_days"], q=4, labels=[4, 3, 2, 1]).astype(int)
    rfm["f_score"] = pd.qcut(rfm["frequency"].rank(method="first"), q=4, labels=[1, 2, 3, 4]).astype(int)
    rfm["m_score"] = pd.qcut(rfm["monetary"].rank(method="first"), q=4, labels=[1, 2, 3, 4]).astype(int)
    rfm["rfm_score"] = rfm["r_score"] + rfm["f_score"] + rfm["m_score"]

    def assign_segment(row: pd.Series) -> str:
        if row["r_score"] >= 3 and row["f_score"] >= 3 and row["m_score"] >= 3:
            return "Champions"
        if row["f_score"] >= 3 and row["m_score"] >= 2:
            return "Loyal Customers"
        if row["r_score"] >= 3 and row["f_score"] <= 2:
            return "Promising / Recent"
        if row["r_score"] == 2:
            return "At Risk"
        return "Hibernating"

    rfm["rfm_segment"] = rfm.apply(assign_segment, axis=1)
    summary = (
        rfm.groupby("rfm_segment")
        .agg(
            customers=("customer_id", "count"),
            avg_recency_days=("recency_days", "mean"),
            avg_frequency=("frequency", "mean"),
            avg_monetary=("monetary", "mean"),
            total_revenue=("monetary", "sum"),
            total_net_profit=("total_net_profit", "sum"),
        )
        .reset_index()
        .sort_values("total_revenue", ascending=False)
    )
    summary["revenue_share_pct"] = (summary["total_revenue"] / summary["total_revenue"].sum()).round(4)
    return rfm, summary


def plot_monthly_revenue_vs_target(monthly_kpi: pd.DataFrame) -> None:
    agg = (
        monthly_kpi.groupby("order_month", as_index=False)
        .agg(net_revenue=("net_revenue", "sum"), revenue_target=("revenue_target", "sum"), net_profit=("net_profit", "sum"))
        .sort_values("order_month")
    )
    fig, ax = plt.subplots(figsize=(11, 5.2))
    x = np.arange(len(agg))
    bars = ax.bar(x, agg["net_revenue"] / 1000, width=0.58, color=PALETTE["blue"], alpha=0.88, label="Actual Net Revenue ($K)")
    ax.plot(x, agg["revenue_target"] / 1000, color=PALETTE["rose"], marker="o", linewidth=2.2, markersize=5, label="Monthly Target ($K)")
    ax.plot(x, agg["net_profit"] / 1000, color=PALETTE["teal"], linestyle="--", marker="s", linewidth=1.8, markersize=4, label="Net Profit ($K)")

    # Highlight Q4 peak
    for bar, val, tgt in zip(bars, agg["net_revenue"], agg["revenue_target"]):
        if val < tgt:
            bar.set_color("#60A5FA")

    ax.set_xticks(x)
    ax.set_xticklabels(agg["order_month"], rotation=45, ha="right", fontsize=8.5)
    ax.yaxis.set_major_formatter(mtick.FormatStrFormatter("$%.0fK"))
    ax.set_title("Monthly Net Revenue vs. Target & Net Profit Trend (2025–2026)", fontsize=13, fontweight="bold", color=PALETTE["navy"], pad=12)
    ax.set_ylabel("USD ($ Thousands)", fontsize=10, color=PALETTE["navy"])
    ax.grid(axis="y", linestyle="--", alpha=0.45, color=PALETTE["grid"])
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(frameon=True, facecolor="white", edgecolor="#E2E8F0", loc="upper left")
    plt.tight_layout()
    plt.savefig(CHART_DIR / "01_monthly_revenue_vs_target.png", dpi=180)
    plt.close()


def plot_channel_category_margins(enriched: pd.DataFrame) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 5.0))

    ch = (
        enriched.groupby("sales_channel", as_index=False)
        .agg(
            net_revenue=("net_revenue", "sum"),
            net_profit=("net_profit", "sum"),
            return_rate=("is_returned", "mean"),
        )
        .sort_values("net_revenue", ascending=True)
    )
    ch["net_margin_pct"] = (ch["net_profit"] / ch["net_revenue"]) * 100
    y1 = np.arange(len(ch))
    ax1.barh(y1 - 0.16, ch["net_revenue"] / 1000, height=0.30, color=PALETTE["blue"], label="Net Revenue ($K)")
    ax1.barh(y1 + 0.16, ch["net_profit"] / 1000, height=0.30, color=PALETTE["teal"], label="Net Profit ($K)")
    ax1.set_yticks(y1)
    ax1.set_yticklabels(ch["sales_channel"], fontsize=9.5, fontweight="bold")
    ax1.xaxis.set_major_formatter(mtick.FormatStrFormatter("$%.0fK"))
    ax1.set_title("Channel Revenue vs. Net Profit", fontsize=12, fontweight="bold", color=PALETTE["navy"])
    for idx, row in ch.reset_index(drop=True).iterrows():
        ax1.text(row["net_profit"] / 1000 + 8, idx + 0.16, f"Margin: {row['net_margin_pct']:.1f}% | Ret: {row['return_rate']*100:.1f}%", va="center", fontsize=8, color=PALETTE["navy"])
    ax1.set_xlim(0, ch["net_revenue"].max() / 1000 * 1.28)
    ax1.grid(axis="x", linestyle="--", alpha=0.4)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(loc="lower right", fontsize=8.5)

    cat = (
        enriched.groupby("category", as_index=False)
        .agg(
            net_revenue=("net_revenue", "sum"),
            net_profit=("net_profit", "sum"),
            return_rate=("is_returned", "mean"),
        )
        .sort_values("net_profit", ascending=True)
    )
    cat["net_margin_pct"] = (cat["net_profit"] / cat["net_revenue"]) * 100
    colors = [PALETTE["rose"] if r > 0.09 else PALETTE["teal"] for r in cat["return_rate"]]
    y2 = np.arange(len(cat))
    ax2.barh(y2, cat["net_margin_pct"], color=colors, height=0.55)
    ax2.set_yticks(y2)
    ax2.set_yticklabels(cat["category"], fontsize=9.5)
    ax2.xaxis.set_major_formatter(mtick.FormatStrFormatter("%.0f%%"))
    ax2.set_title("Net Margin % by Category (Red = High Return)", fontsize=11.5, fontweight="bold", color=PALETTE["navy"])
    for idx, row in cat.reset_index(drop=True).iterrows():
        ax2.text(row["net_margin_pct"] + 0.6, idx, f"{row['net_margin_pct']:.1f}% (Ret {row['return_rate']*100:.1f}%)", va="center", fontsize=8.2, color=PALETTE["navy"])
    ax2.set_xlim(0, cat["net_margin_pct"].max() * 1.32)
    ax2.grid(axis="x", linestyle="--", alpha=0.4)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    plt.tight_layout()
    plt.savefig(CHART_DIR / "02_channel_and_category_margins.png", dpi=180)
    plt.close()


def plot_rfm_segments(rfm_summary: pd.DataFrame) -> None:
    df = rfm_summary.sort_values("total_revenue", ascending=True)
    fig, ax = plt.subplots(figsize=(10.5, 4.8))
    colors = [PALETTE["slate"], PALETTE["amber"], "#3B82F6", PALETTE["teal"], PALETTE["navy"]]
    bars = ax.barh(df["rfm_segment"], df["total_revenue"] / 1000, color=colors[: len(df)], height=0.55)
    ax.xaxis.set_major_formatter(mtick.FormatStrFormatter("$%.0fK"))
    ax.set_title("Customer RFM Segment Revenue Contribution & LTV", fontsize=13, fontweight="bold", color=PALETTE["navy"], pad=10)
    for bar, (_, row) in zip(bars, df.iterrows()):
        ax.text(
            bar.get_width() + 8,
            bar.get_y() + bar.get_height() / 2,
            f"${row['total_revenue']/1000:,.1f}K ({row['revenue_share_pct']*100:.1f}%) | {int(row['customers']):,} custs | Avg LTV ${row['avg_monetary']:,.0f}",
            va="center",
            fontsize=8.5,
            color=PALETTE["navy"],
        )
    ax.set_xlim(0, df["total_revenue"].max() / 1000 * 1.48)
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    plt.savefig(CHART_DIR / "03_rfm_customer_segments.png", dpi=180)
    plt.close()


def plot_cohort_heatmap(retention: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(11.5, 5.8))
    data = retention.values * 100.0
    im = ax.imshow(data, cmap="YlGnBu", aspect="auto", vmin=0, vmax=55)

    ax.set_xticks(np.arange(retention.shape[1]))
    ax.set_xticklabels([f"M+{c}" for c in retention.columns], fontsize=9)
    ax.set_yticks(np.arange(retention.shape[0]))
    ax.set_yticklabels(retention.index, fontsize=9)

    for i in range(data.shape[0]):
        for j in range(data.shape[1]):
            val = data[i, j]
            if val > 0:
                txt_color = "white" if val > 32 else PALETTE["navy"]
                ax.text(j, i, f"{val:.0f}%", ha="center", va="center", color=txt_color, fontsize=8)

    ax.set_title("2025 Monthly Customer Cohort Repeat Purchase Retention (%)", fontsize=13, fontweight="bold", color=PALETTE["navy"], pad=12)
    ax.set_xlabel("Months Since First Purchase", fontsize=10)
    ax.set_ylabel("Acquisition Cohort", fontsize=10)
    cbar = plt.colorbar(im, ax=ax, fraction=0.025, pad=0.02)
    cbar.set_label("Retention %", fontsize=9)
    plt.tight_layout()
    plt.savefig(CHART_DIR / "04_cohort_retention_heatmap.png", dpi=180)
    plt.close()


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    try:
        qc_df = run_sql_checks(conn)
        enriched = pd.read_sql_query("SELECT * FROM vw_order_enriched", conn)
        monthly_kpi = pd.read_sql_query("SELECT * FROM vw_monthly_regional_kpis", conn)
    finally:
        conn.close()

    rfm_customers, rfm_summary = compute_rfm(enriched)
    cohort_retention = compute_cohort_retention(enriched)

    # Save analytical CSVs for Excel & Power BI
    rfm_customers.to_csv(CLEAN_DIR / "rfm_customers.csv", index=False)
    rfm_summary.to_csv(CLEAN_DIR / "rfm_segment_summary.csv", index=False)
    cohort_retention.to_csv(CLEAN_DIR / "cohort_retention_matrix.csv")
    monthly_kpi.to_csv(CLEAN_DIR / "monthly_regional_kpis.csv", index=False)

    # Generate high-res charts
    plot_monthly_revenue_vs_target(monthly_kpi)
    plot_channel_category_margins(enriched)
    plot_rfm_segments(rfm_summary)
    plot_cohort_heatmap(cohort_retention)

    # Compute executive KPI summary metrics
    completed = enriched.loc[enriched["is_returned"] == 0]
    repeat_customers = int((completed.groupby("customer_id")["order_id"].count() >= 2).sum())
    active_customers = int(completed["customer_id"].nunique())

    # Delivery delay impact on returns (NumPy group comparison)
    slow_ret = float(enriched.loc[enriched["delivery_days"] >= 8, "is_returned"].mean())
    fast_ret = float(enriched.loc[enriched["delivery_days"] < 8, "is_returned"].mean())

    # 2025 vs 2026 YoY comparison (Jan-Nov like-for-like)
    ytd_25 = enriched.loc[(enriched["order_year"] == 2025) & (enriched["order_month"] <= "2025-11")]
    ytd_26 = enriched.loc[enriched["order_year"] == 2026]

    summary = {
        "sql_quality_checks_passed": int(len(qc_df)),
        "total_cleaned_orders": int(len(enriched)),
        "completed_orders": int(len(completed)),
        "returned_orders": int(enriched["is_returned"].sum()),
        "overall_return_rate_pct": round(float(enriched["is_returned"].mean() * 100), 2),
        "total_net_revenue": round(float(enriched["net_revenue"].sum()), 2),
        "total_gross_profit": round(float(enriched["gross_profit"].sum()), 2),
        "total_net_profit": round(float(enriched["net_profit"].sum()), 2),
        "gross_margin_pct": round(float(enriched["gross_profit"].sum() / enriched["net_revenue"].sum() * 100), 2),
        "net_margin_pct": round(float(enriched["net_profit"].sum() / enriched["net_revenue"].sum() * 100), 2),
        "avg_order_value": round(float(completed["net_revenue"].mean()), 2),
        "active_customers": active_customers,
        "repeat_customers": repeat_customers,
        "repeat_purchase_rate_pct": round(repeat_customers / active_customers * 100, 2),
        "slow_delivery_return_rate_pct": round(slow_ret * 100, 2),
        "fast_delivery_return_rate_pct": round(fast_ret * 100, 2),
        "ytd_2025_net_revenue": round(float(ytd_25["net_revenue"].sum()), 2),
        "ytd_2026_net_revenue": round(float(ytd_26["net_revenue"].sum()), 2),
        "ytd_2025_net_margin_pct": round(float(ytd_25["net_profit"].sum() / ytd_25["net_revenue"].sum() * 100), 2),
        "ytd_2026_net_margin_pct": round(float(ytd_26["net_profit"].sum() / ytd_26["net_revenue"].sum() * 100), 2),
        "total_target_revenue": round(float(monthly_kpi["revenue_target"].sum()), 2),
        "target_attainment_pct": round(float(enriched["net_revenue"].sum() / monthly_kpi["revenue_target"].sum() * 100), 2),
    }
    (CLEAN_DIR / "eda_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("EDA & charts complete. Summary:")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
