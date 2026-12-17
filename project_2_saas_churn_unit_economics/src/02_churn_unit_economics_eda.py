"""
Exploratory Data Analysis, MRR Waterfall, Unit Economics & Churn Driver Analysis
for Project 2: CloudPulse B2B SaaS Churn & Product Adoption Intelligence.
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
DB_PATH = BASE_DIR / "data" / "saas_analytics.db"
SQL_DIR = BASE_DIR / "sql"
CLEAN_DIR = BASE_DIR / "data" / "cleaned"
CHART_DIR = BASE_DIR / "assets" / "charts"
CHART_DIR.mkdir(parents=True, exist_ok=True)

PALETTE = {
    "navy": "#0F172A",
    "indigo": "#4F46E5",
    "teal": "#0D9488",
    "amber": "#D97706",
    "rose": "#E11D48",
    "slate": "#64748B",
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
    lines = [ln for ln in sql_text.splitlines() if not ln.strip().startswith("--")]
    stmts = [s.strip() for s in "\n".join(lines).split(";") if s.strip()]
    qc_df = pd.concat([pd.read_sql_query(s, conn) for s in stmts], ignore_index=True)
    assert (qc_df["issue_count"] == 0).all(), f"SaaS QC failed:\n{qc_df}"
    return qc_df


def compute_saas_cohorts(billing: pd.DataFrame) -> pd.DataFrame:
    df = billing.copy()
    df["bill_p"] = pd.PeriodIndex(df["billing_month"], freq="M")
    first_p = df.groupby("account_id")["bill_p"].min().rename("cohort_month")
    df = df.merge(first_p, on="account_id")
    df["cohort_idx"] = (df["bill_p"] - df["cohort_month"]).apply(lambda x: x.n)

    active = df.loc[df["movement_type"] != "Churned"]
    counts = active.groupby(["cohort_month", "cohort_idx"])["account_id"].nunique().unstack(fill_value=0)
    retention = counts.divide(counts[0], axis=0)
    retention.index = retention.index.astype(str)
    cols = [c for c in range(12) if c in retention.columns]
    return retention.loc[retention.index <= "2025-12", cols].round(4)


def compute_risk_watchlist(health: pd.DataFrame) -> pd.DataFrame:
    active = health.loc[health["is_churned"] == 0].copy()
    # Composite heuristic churn risk score (0-100)
    score = (
        np.where(active["onboarding_completed"] == 0, 35, 0)
        + np.where(active["avg_seat_utilization"] < 0.35, 35, np.where(active["avg_seat_utilization"] < 0.50, 15, 0))
        + np.minimum(active["sla_breaches"] * 15, 30)
    )
    active["churn_risk_score"] = score
    active["risk_tier"] = np.where(
        score >= 60, "Critical", np.where(score >= 35, "High", np.where(score >= 15, "Watch", "Healthy"))
    )
    active["at_risk_arr"] = np.round(active["latest_mrr"] * 12, 2)
    return active.sort_values(["churn_risk_score", "at_risk_arr"], ascending=[False, False])


def plot_mrr_waterfall(wf: pd.DataFrame) -> None:
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11.5, 7.6), sharex=True, gridspec_kw={"height_ratios": [1.1, 1]})
    x = np.arange(len(wf))

    ax1.plot(x, wf["ending_arr"] / 1e6, color=PALETTE["indigo"], marker="o", linewidth=2.4, markersize=5, label="Ending ARR ($M)")
    ax1.fill_between(x, 0, wf["ending_arr"] / 1e6, color=PALETTE["indigo"], alpha=0.10)
    ax1.yaxis.set_major_formatter(mtick.FormatStrFormatter("$%.2fM"))
    ax1.set_title("CloudPulse B2B SaaS — Ending ARR Growth & Monthly MRR Movements (2025–2026)", fontsize=13, fontweight="bold", color=PALETTE["navy"], pad=10)
    ax1.grid(axis="y", linestyle="--", alpha=0.45)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(loc="upper left")

    ax2.bar(x, wf["new_mrr"] / 1000, width=0.55, color=PALETTE["indigo"], label="New MRR ($K)")
    ax2.bar(x, wf["expansion_mrr"] / 1000, bottom=wf["new_mrr"] / 1000, width=0.55, color=PALETTE["teal"], label="Expansion MRR ($K)")
    ax2.bar(x, wf["churned_mrr"] / 1000, width=0.55, color=PALETTE["rose"], label="Churned MRR ($K)")
    ax2.bar(x, wf["contraction_mrr"] / 1000, bottom=wf["churned_mrr"] / 1000, width=0.55, color=PALETTE["amber"], label="Contraction MRR ($K)")
    ax2.axhline(0, color=PALETTE["navy"], linewidth=0.9)
    ax2.set_xticks(x)
    ax2.set_xticklabels(wf["billing_month"], rotation=45, ha="right", fontsize=8.5)
    ax2.yaxis.set_major_formatter(mtick.FormatStrFormatter("$%.0fK"))
    ax2.set_ylabel("MRR Delta ($K)")
    ax2.set_ylim(-25, wf["new_mrr"].max() / 1000 * 1.18)
    ax2.grid(axis="y", linestyle="--", alpha=0.45)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(ncol=4, loc="upper right", fontsize=8.5)

    plt.tight_layout()
    plt.savefig(CHART_DIR / "01_mrr_waterfall_and_arr.png", dpi=180)
    plt.close()


def plot_unit_economics(unit_df: pd.DataFrame) -> None:
    df = unit_df.sort_values("arpu_mrr")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.8))

    y = np.arange(len(df))
    ax1.barh(y - 0.16, df["implied_ltv_usd"] / 1000, height=0.30, color=PALETTE["teal"], label="Implied LTV ($K)")
    ax1.barh(y + 0.16, df["avg_cac"] / 1000, height=0.30, color=PALETTE["slate"], label="Avg CAC ($K)")
    ax1.set_yticks(y)
    ax1.set_yticklabels(df["plan_tier"], fontweight="bold")
    ax1.xaxis.set_major_formatter(mtick.FormatStrFormatter("$%.0fK"))
    ax1.set_title("Unit Economics: LTV vs. CAC by Plan Tier", fontsize=12, fontweight="bold", color=PALETTE["navy"])
    for idx, row in df.reset_index(drop=True).iterrows():
        ax1.text(row["implied_ltv_usd"] / 1000 + 0.8, idx - 0.16, f"LTV:CAC = {row['ltv_to_cac_ratio']:.1f}x", va="center", fontsize=8.5, fontweight="bold", color=PALETTE["navy"])
    ax1.set_xlim(0, df["implied_ltv_usd"].max() / 1000 * 1.32)
    ax1.grid(axis="x", linestyle="--", alpha=0.4)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(loc="lower right")

    colors = [PALETTE["indigo"] if n >= 100 else PALETTE["rose"] for n in df["net_revenue_retention_pct"]]
    bars = ax2.bar(df["plan_tier"], df["net_revenue_retention_pct"], width=0.48, color=colors)
    ax2.axhline(100, color=PALETTE["navy"], linestyle="--", linewidth=1.2, label="100% NRR Benchmark")
    ax2.set_title("Monthly Net Revenue Retention (NRR %) & Logo Churn", fontsize=11.5, fontweight="bold", color=PALETTE["navy"])
    ax2.yaxis.set_major_formatter(mtick.FormatStrFormatter("%.1f%%"))
    ax2.set_ylim(90, max(104, df["net_revenue_retention_pct"].max() + 2))
    for bar, (_, row) in zip(bars, df.iterrows()):
        ax2.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.3, f"{row['net_revenue_retention_pct']:.2f}%\n(Churn {row['monthly_logo_churn_pct']:.2f}%)", ha="center", va="bottom", fontsize=8.3, color=PALETTE["navy"])
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(loc="lower right")

    plt.tight_layout()
    plt.savefig(CHART_DIR / "02_tier_unit_economics.png", dpi=180)
    plt.close()


def plot_churn_drivers(drivers: pd.DataFrame, billing: pd.DataFrame, tickets: pd.DataFrame) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.9))

    labels = [
        f"{'Onboarded' if r['onboarding_completed']==1 else 'Not Onboarded'}\n& {r['utilization_band'].split(' ')[0]} Util"
        for _, r in drivers.iterrows()
    ]
    colors = [PALETTE["rose"] if r["cumulative_churn_rate_pct"] > 50 else (PALETTE["amber"] if r["cumulative_churn_rate_pct"] > 38 else PALETTE["teal"]) for _, r in drivers.iterrows()]
    bars = ax1.barh(labels[::-1], drivers["cumulative_churn_rate_pct"].values[::-1], color=colors[::-1], height=0.55)
    ax1.xaxis.set_major_formatter(mtick.FormatStrFormatter("%.0f%%"))
    ax1.set_title("Churn Rate by Onboarding & Seat Utilization", fontsize=11.8, fontweight="bold", color=PALETTE["navy"])
    for bar in bars:
        ax1.text(bar.get_width() + 1.0, bar.get_y() + bar.get_height() / 2, f"{bar.get_width():.1f}%", va="center", fontsize=8.8, fontweight="bold", color=PALETTE["navy"])
    ax1.set_xlim(0, drivers["cumulative_churn_rate_pct"].max() * 1.22)
    ax1.grid(axis="x", linestyle="--", alpha=0.4)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Monthly hazard rate (avoids survivorship bias): join monthly billing to same-month SLA breaches
    tkt_m = tickets.assign(billing_month=tickets["created_date"].str.slice(0, 7)).groupby(["account_id", "billing_month"], as_index=False)["sla_breached"].max()
    m_risk = billing.loc[billing["movement_type"] != "New"].merge(tkt_m, on=["account_id", "billing_month"], how="left")
    m_risk["sla_flag"] = np.where(m_risk["sla_breached"].fillna(0) > 0, "Month w/ SLA Breach", "No SLA Breach")
    m_risk["is_churn_evt"] = (m_risk["movement_type"] == "Churned").astype(int)
    sla_grp = m_risk.groupby("sla_flag", as_index=False).agg(monthly_churn_pct=("is_churn_evt", lambda s: s.mean() * 100), obs=("account_id", "count"))
    sla_grp = sla_grp.sort_values("monthly_churn_pct", ascending=False)

    b2 = ax2.bar(sla_grp["sla_flag"], sla_grp["monthly_churn_pct"], width=0.46, color=[PALETTE["rose"], PALETTE["teal"]])
    ax2.yaxis.set_major_formatter(mtick.FormatStrFormatter("%.1f%%"))
    ax2.set_title("Monthly Churn Hazard: Support SLA Breach Impact", fontsize=11.8, fontweight="bold", color=PALETTE["navy"])
    for bar, (_, row) in zip(b2, sla_grp.iterrows()):
        ax2.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.18, f"{row['monthly_churn_pct']:.2f}% / mo\n({int(row['obs']):,} acct-mos)", ha="center", va="bottom", fontsize=8.6, color=PALETTE["navy"])
    ax2.set_ylim(0, sla_grp["monthly_churn_pct"].max() * 1.30)
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    plt.tight_layout()
    plt.savefig(CHART_DIR / "03_churn_drivers_and_sla.png", dpi=180)
    plt.close()


def plot_saas_cohort_heatmap(cohorts: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(11.5, 5.6))
    data = cohorts.values * 100.0
    im = ax.imshow(data, cmap="BuPu", aspect="auto", vmin=30, vmax=100)

    ax.set_xticks(np.arange(cohorts.shape[1]))
    ax.set_xticklabels([f"M+{c}" for c in cohorts.columns], fontsize=9)
    ax.set_yticks(np.arange(cohorts.shape[0]))
    ax.set_yticklabels(cohorts.index, fontsize=9)

    for i in range(data.shape[0]):
        for j in range(data.shape[1]):
            val = data[i, j]
            if val > 0:
                ax.text(j, i, f"{val:.0f}%", ha="center", va="center", color="white" if val > 68 else PALETTE["navy"], fontsize=8)

    ax.set_title("2025 Monthly SaaS Account Logo Retention Heatmap (%)", fontsize=13, fontweight="bold", color=PALETTE["navy"], pad=12)
    ax.set_xlabel("Months Since Subscription Start")
    ax.set_ylabel("Signup Cohort")
    cbar = plt.colorbar(im, ax=ax, fraction=0.025, pad=0.02)
    cbar.set_label("Logo Retention %")
    plt.tight_layout()
    plt.savefig(CHART_DIR / "04_saas_cohort_retention.png", dpi=180)
    plt.close()


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    try:
        qc_df = run_sql_checks(conn)
        billing = pd.read_sql_query("SELECT * FROM fact_billing_monthly", conn)
        health = pd.read_sql_query("SELECT * FROM vw_account_health_latest", conn)
        tickets = pd.read_sql_query("SELECT * FROM fact_support_tickets", conn)

        # Execute analytical SQL queries directly
        sql_text = (SQL_DIR / "03_mrr_nrr_churn_analysis.sql").read_text(encoding="utf-8")
        lines = [ln for ln in sql_text.splitlines() if not ln.strip().startswith("--")]
        stmts = [s.strip() for s in "\n".join(lines).split(";") if s.strip()]
        waterfall = pd.read_sql_query(stmts[0], conn)
        unit_econ = pd.read_sql_query(stmts[1], conn)
        drivers = pd.read_sql_query(stmts[2], conn)
    finally:
        conn.close()

    cohorts = compute_saas_cohorts(billing)
    watchlist = compute_risk_watchlist(health)

    waterfall.to_csv(CLEAN_DIR / "mrr_waterfall_monthly.csv", index=False)
    unit_econ.to_csv(CLEAN_DIR / "tier_unit_economics.csv", index=False)
    drivers.to_csv(CLEAN_DIR / "churn_driver_summary.csv", index=False)
    cohorts.to_csv(CLEAN_DIR / "saas_cohort_retention.csv")
    watchlist.to_csv(CLEAN_DIR / "account_risk_watchlist.csv", index=False)

    plot_mrr_waterfall(waterfall)
    plot_unit_economics(unit_econ)
    plot_churn_drivers(drivers, billing, tickets)
    plot_saas_cohort_heatmap(cohorts)

    latest_wf = waterfall.iloc[-1]
    first_wf = waterfall.iloc[0]
    crit_high = watchlist.loc[watchlist["risk_tier"].isin(["Critical", "High"])]

    # NumPy statistical comparison: churned vs retained seat utilization
    retained_util = float(health.loc[health["is_churned"] == 0, "avg_seat_utilization"].mean() * 100)
    churned_util = float(health.loc[health["is_churned"] == 1, "avg_seat_utilization"].mean() * 100)

    summary = {
        "sql_quality_checks_passed": int(len(qc_df)),
        "total_accounts": int(len(health)),
        "active_accounts_latest": int(latest_wf["active_accounts"]),
        "ending_mrr_latest": float(latest_wf["ending_mrr"]),
        "ending_arr_latest": float(latest_wf["ending_arr"]),
        "arr_growth_multiple": round(float(latest_wf["ending_arr"] / max(first_wf["ending_arr"], 1)), 2),
        "overall_cumulative_churned_accounts": int(health["is_churned"].sum()),
        "retained_avg_seat_utilization_pct": round(retained_util, 1),
        "churned_avg_seat_utilization_pct": round(churned_util, 1),
        "critical_high_risk_active_accounts": int(len(crit_high)),
        "at_risk_arr_critical_high": round(float(crit_high["at_risk_arr"].sum()), 2),
        "unit_economics_by_tier": unit_econ.to_dict(orient="records"),
    }
    (CLEAN_DIR / "saas_eda_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("SaaS EDA & charts complete.")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
