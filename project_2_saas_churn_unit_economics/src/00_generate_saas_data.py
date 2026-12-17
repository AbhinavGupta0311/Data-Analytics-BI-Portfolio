"""
Generate realistic, intentionally messy raw datasets for Project 2:
CloudPulse B2B SaaS Churn, Unit Economics & Product Adoption Intelligence (2025-2026).

Creates 4 relational tables with realistic SaaS dynamics (expansion, contraction,
onboarding friction, seat utilization, SLA breaches driving churn) plus real-world
data quality flaws for the ETL pipeline to clean and audit.
"""

from pathlib import Path
import numpy as np
import pandas as pd

SEED = 108
rng = np.random.default_rng(SEED)

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

MONTHS = pd.period_range("2025-01", "2026-11", freq="M")


def generate_accounts() -> pd.DataFrame:
    n_accounts = 2200
    tiers = ["Starter", "Growth", "Enterprise"]
    tier_probs = [0.50, 0.36, 0.14]
    industries = ["FinTech", "E-Commerce", "HealthTech", "Logistics", "EdTech"]
    channels = ["Inbound Content", "Outbound Sales", "Partner Referral", "Paid Search", "Product-Led"]
    countries = ["United States", "United Kingdom", "Canada", "Germany", "India", "Australia"]
    country_probs = [0.46, 0.16, 0.12, 0.10, 0.10, 0.06]

    chosen_tiers = rng.choice(tiers, size=n_accounts, p=tier_probs)
    chosen_channels = rng.choice(channels, size=n_accounts, p=[0.24, 0.22, 0.14, 0.20, 0.20])

    # Signup distributed from 2024-09 to 2026-09
    signup_offsets = rng.integers(0, 740, size=n_accounts)
    signup_dates = pd.to_datetime("2024-09-01") + pd.to_timedelta(signup_offsets, unit="D")

    # Realistic CAC by tier & channel
    base_cac = np.where(chosen_tiers == "Enterprise", 2400.0, np.where(chosen_tiers == "Growth", 620.0, 165.0))
    ch_mult = np.where(chosen_channels == "Outbound Sales", 1.35, np.where(chosen_channels == "Paid Search", 1.20, 0.78))
    cac_usd = np.round(base_cac * ch_mult * rng.uniform(0.82, 1.22, size=n_accounts), 2)

    licensed_seats = np.where(
        chosen_tiers == "Enterprise",
        rng.integers(20, 65, size=n_accounts),
        np.where(chosen_tiers == "Growth", rng.integers(6, 20, size=n_accounts), rng.integers(2, 6, size=n_accounts)),
    )

    # Onboarding completion (Growth & Outbound have friction)
    onb_prob = np.where(chosen_tiers == "Enterprise", 0.88, np.where(chosen_tiers == "Growth", 0.68, 0.74))
    onboarding_completed = (rng.random(n_accounts) < onb_prob).astype(int)

    df = pd.DataFrame(
        {
            "account_id": [f"ACC-{30001 + i}" for i in range(n_accounts)],
            "company_name": [f"ClientCorp {30001 + i}" for i in range(n_accounts)],
            "signup_date": signup_dates.strftime("%Y-%m-%d"),
            "plan_tier": chosen_tiers,
            "industry": rng.choice(industries, size=n_accounts),
            "acquisition_channel": chosen_channels,
            "country": rng.choice(countries, size=n_accounts, p=country_probs),
            "licensed_seats": licensed_seats,
            "cac_usd": cac_usd,
            "onboarding_completed": onboarding_completed,
        }
    )

    # Inject messy account anomalies
    dirty = rng.choice(df.index, size=110, replace=False)
    df.loc[dirty[:40], "country"] = df.loc[dirty[:40], "country"].replace(
        {"United States": "USA", "United Kingdom": "UK", "Germany": "DE"}
    )
    df.loc[dirty[40:75], "industry"] = " " + df.loc[dirty[40:75], "industry"].str.lower() + " "
    df.loc[dirty[75:], "cac_usd"] = np.nan

    dups = df.sample(24, random_state=SEED)
    df = pd.concat([df, dups], ignore_index=True)
    return df


def simulate_lifecycle(accounts: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    clean_acc = accounts.drop_duplicates(subset=["account_id"]).copy()
    clean_acc["signup_period"] = pd.to_datetime(clean_acc["signup_date"]).dt.to_period("M")

    tier_base_mrr = {"Starter": 49.0, "Growth": 199.0, "Enterprise": 799.0}
    billing_rows = []
    usage_rows = []
    ticket_rows = []
    inv_seq = 500001
    tkt_seq = 80001

    for _, acc in clean_acc.iterrows():
        acc_id = acc["account_id"]
        tier = acc["plan_tier"]
        seats = int(acc["licensed_seats"])
        onb = int(acc["onboarding_completed"])
        start_p = max(acc["signup_period"], MONTHS[0])
        if start_p > MONTHS[-1]:
            continue

        current_mrr = tier_base_mrr[tier] + (seats * (6.0 if tier == "Enterprise" else 3.0))
        current_mrr = round(current_mrr, 2)
        active = True

        # Underlying product adoption propensity
        base_util = rng.uniform(0.58, 0.92) if onb == 1 else rng.uniform(0.18, 0.52)

        for p in MONTHS:
            if p < start_p:
                continue
            if not active:
                break

            m_str = p.strftime("%Y-%m")
            is_first = p == start_p

            # Product usage telemetry for this active month
            util_ratio = float(np.clip(base_util + rng.normal(0, 0.09), 0.08, 1.0))
            active_seats = max(1, int(round(seats * util_ratio)))
            logins = int(max(2, active_seats * rng.uniform(6, 22)))
            reports = int(max(0, active_seats * rng.uniform(1.5, 8.0)))
            api_calls = int(max(0, active_seats * (180 if tier == "Enterprise" else 45) * rng.uniform(0.4, 1.6)))

            # Support ticket generation (higher probability if low onboarding or Growth scaling)
            tkt_prob = 0.24 if onb == 0 else (0.20 if tier == "Enterprise" else 0.14)
            sla_breach_this_month = False
            if rng.random() < tkt_prob:
                n_tkts = int(rng.choice([1, 1, 2]))
                for _ in range(n_tkts):
                    prio = rng.choice(["Low", "Medium", "High", "Urgent"], p=[0.28, 0.42, 0.22, 0.08])
                    first_resp = round(float(rng.exponential(3.2 if tier == "Enterprise" else 6.8)), 2)
                    res_hrs = round(first_resp + float(rng.exponential(14.0 if prio in ("High", "Urgent") else 9.0)), 2)
                    breached = int((prio in ("High", "Urgent") and first_resp > 4.0) or res_hrs > 36.0)
                    if breached:
                        sla_breach_this_month = True
                    csat = int(np.clip(round(4.6 - (1.5 if breached else 0.2) + rng.normal(0, 0.6)), 1, 5))
                    ticket_rows.append(
                        {
                            "ticket_id": f"TKT-{tkt_seq}",
                            "account_id": acc_id,
                            "created_date": f"{m_str}-{int(rng.integers(1, 28)):02d}",
                            "priority": prio,
                            "category": rng.choice(["Billing", "Data Connector", "Dashboard Bug", "Permissions", "Onboarding"]),
                            "first_response_hrs": first_resp,
                            "resolution_hrs": res_hrs,
                            "sla_breached": breached,
                            "csat_score": csat,
                        }
                    )
                    tkt_seq += 1

            # Determine billing movement for this month
            if is_first:
                movement = "New"
                new_mrr = current_mrr
            else:
                # Churn driver logic: Growth tier + incomplete onboarding + low utilization + SLA breach
                churn_prob = 0.014 if tier == "Enterprise" else (0.042 if tier == "Growth" else 0.032)
                if onb == 0:
                    churn_prob += 0.048
                if util_ratio < 0.38:
                    churn_prob += 0.045
                if sla_breach_this_month:
                    churn_prob += 0.038

                r = rng.random()
                if r < churn_prob:
                    movement = "Churned"
                    new_mrr = 0.0
                    active = False
                elif r < churn_prob + (0.095 if util_ratio > 0.72 else 0.03):
                    movement = "Expansion"
                    new_mrr = round(current_mrr * rng.uniform(1.12, 1.30), 2)
                elif r < churn_prob + 0.125:
                    movement = "Contraction"
                    new_mrr = round(max(29.0, current_mrr * rng.uniform(0.75, 0.90)), 2)
                else:
                    movement = "Flat"
                    new_mrr = current_mrr

            mrr_delta = round(new_mrr - (0.0 if is_first else current_mrr), 2)
            discount_pct = round(float(rng.choice([0.0, 0.0, 0.0, 0.10, 0.15])), 2)
            billed_amt = round(new_mrr * (1 - discount_pct), 2)

            billing_rows.append(
                {
                    "invoice_id": f"INV-{inv_seq}",
                    "account_id": acc_id,
                    "billing_month": m_str,
                    "invoice_date": f"{m_str}-01",
                    "plan_tier": tier,
                    "prev_mrr_usd": 0.0 if is_first else current_mrr,
                    "mrr_usd": new_mrr,
                    "mrr_delta_usd": mrr_delta,
                    "movement_type": movement,
                    "discount_pct": discount_pct,
                    "billed_amount_usd": billed_amt,
                    "payment_status": "Void" if movement == "Churned" else rng.choice(["Paid", "Paid", "Paid", "Past Due"], p=[0.88, 0.05, 0.04, 0.03]),
                }
            )
            inv_seq += 1

            usage_rows.append(
                {
                    "account_id": acc_id,
                    "usage_month": m_str,
                    "licensed_seats": seats,
                    "active_seats": active_seats,
                    "seat_utilization_pct": round(active_seats / seats, 4),
                    "monthly_logins": logins,
                    "reports_exported": reports,
                    "api_calls": api_calls,
                }
            )

            current_mrr = new_mrr

    billing_df = pd.DataFrame(billing_rows)
    usage_df = pd.DataFrame(usage_rows)
    tickets_df = pd.DataFrame(ticket_rows)

    # Inject dirty data into billing_df
    billing_df["mrr_usd"] = billing_df["mrr_usd"].astype(object)
    c_idx = rng.choice(billing_df.index, size=140, replace=False)
    billing_df.loc[c_idx, "mrr_usd"] = billing_df.loc[c_idx, "mrr_usd"].apply(lambda v: f"${float(v):.2f}")

    bad_mrr = rng.choice(billing_df.index, size=18, replace=False)
    billing_df.loc[bad_mrr, "mrr_usd"] = -99.0

    d_idx = rng.choice(billing_df.index, size=200, replace=False)
    billing_df.loc[d_idx, "invoice_date"] = pd.to_datetime(billing_df.loc[d_idx, "invoice_date"]).dt.strftime("%d/%m/%Y")

    billing_df = pd.concat([billing_df, billing_df.sample(60, random_state=SEED)], ignore_index=True)

    # Inject dirty data into tickets_df
    if len(tickets_df) > 200:
        t_idx = rng.choice(tickets_df.index, size=180, replace=False)
        tickets_df.loc[t_idx[:120], "csat_score"] = np.nan  # Non-respondents
        tickets_df.loc[t_idx[120:155], "priority"] = " " + tickets_df.loc[t_idx[120:155], "priority"].str.lower() + " "
        tickets_df.loc[t_idx[155:175], "first_response_hrs"] = 9999.0  # Logging bug outlier

    return billing_df, usage_df, tickets_df


def main() -> None:
    accounts = generate_accounts()
    billing, usage, tickets = simulate_lifecycle(accounts)

    accounts.to_csv(RAW_DIR / "accounts_raw.csv", index=False)
    billing.to_csv(RAW_DIR / "subscriptions_billing_raw.csv", index=False)
    usage.to_csv(RAW_DIR / "product_usage_monthly.csv", index=False)
    tickets.to_csv(RAW_DIR / "support_tickets_raw.csv", index=False)

    print(
        f"Generated SaaS raw data in {RAW_DIR}: "
        f"accounts={len(accounts)}, billing={len(billing)}, usage={len(usage)}, tickets={len(tickets)}"
    )


if __name__ == "__main__":
    main()
