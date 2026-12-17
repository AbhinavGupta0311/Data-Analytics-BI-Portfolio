"""
Automated Weekly & Cross-Departmental SaaS MIS Reporting Pack
for Project 2: CloudPulse B2B SaaS Churn & Unit Economics.

Outputs:
- excel/Automated_MIS_Departmental_Pack.xlsx (Executive Flash, Weekly SLA MIS, Finance Billing, Product Adoption, CS Playbooks)
- reports/Automated_MIS_Briefing.md (Automated cross-departmental MIS digest)
"""

import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "saas_analytics.db"
CLEAN_DIR = BASE_DIR / "data" / "cleaned"
EXCEL_DIR = BASE_DIR / "excel"
REPORTS_DIR = BASE_DIR / "reports"

NAVY = PatternFill("solid", fgColor="0F172A")
HDR = PatternFill("solid", fgColor="312E81")
ZEBRA = PatternFill("solid", fgColor="F8FAFC")
ALERT_FILL = PatternFill("solid", fgColor="FEE2E2")
OK_FILL = PatternFill("solid", fgColor="DCFCE7")

FONT_TITLE = Font(name="Calibri", size=14, bold=True, color="FFFFFF")
FONT_HDR = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
FONT_BOLD = Font(name="Calibri", size=10, bold=True, color="0F172A")
FONT_BODY = Font(name="Calibri", size=10, color="1E293B")
BORDER = Border(
    left=Side(style="thin", color="CBD5E1"),
    right=Side(style="thin", color="CBD5E1"),
    top=Side(style="thin", color="CBD5E1"),
    bottom=Side(style="thin", color="CBD5E1"),
)


def style_hdr(ws, row_idx: int, ncols: int) -> None:
    ws.row_dimensions[row_idx].height = 24
    for c in range(1, ncols + 1):
        cell = ws.cell(row=row_idx, column=c)
        cell.fill = HDR
        cell.font = FONT_HDR
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER


def auto_fit(ws, min_w: int = 12, max_w: int = 36) -> None:
    for col in ws.columns:
        letter = get_column_letter(col[0].column)
        mx = max((len("$123,456.78") if str(c.value or "").startswith("=") else len(str(c.value or ""))) for c in col)
        ws.column_dimensions[letter].width = max(min_w, min(max_w, mx + 4))


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    try:
        billing = pd.read_sql_query("SELECT * FROM fact_billing_monthly", conn)
        usage = pd.read_sql_query("SELECT * FROM fact_usage_monthly", conn)
        tickets = pd.read_sql_query("SELECT * FROM fact_support_tickets", conn)
        accounts = pd.read_sql_query("SELECT * FROM dim_accounts", conn)
    finally:
        conn.close()

    watchlist = pd.read_csv(CLEAN_DIR / "account_risk_watchlist.csv")
    waterfall = pd.read_csv(CLEAN_DIR / "mrr_waterfall_monthly.csv")
    latest_month = str(waterfall["billing_month"].iloc[-1])

    # 1. Weekly Support SLA MIS (last 16 ISO weeks)
    tickets["created_dt"] = pd.to_datetime(tickets["created_date"])
    tickets["iso_week"] = tickets["created_dt"].dt.strftime("%Y-W%V")
    weekly_sla = (
        tickets.groupby("iso_week", as_index=False)
        .agg(
            tickets=("ticket_id", "count"),
            sla_breaches=("sla_breached", "sum"),
            avg_first_response_hrs=("first_response_hrs", "mean"),
            avg_resolution_hrs=("resolution_hrs", "mean"),
            avg_csat=("csat_score", "mean"),
        )
        .sort_values("iso_week")
        .tail(16)
        .reset_index(drop=True)
    )

    # 2. Finance Billing Collections MIS (by month & payment_status)
    fin_bill = (
        billing.loc[billing["billing_month"] >= "2026-01"]
        .groupby(["billing_month", "payment_status"], as_index=False)
        .agg(invoices=("invoice_id", "count"), mrr_usd=("mrr_usd", "sum"), billed_usd=("billed_amount_usd", "sum"))
        .sort_values(["billing_month", "payment_status"])
        .reset_index(drop=True)
    )

    # 3. Product Adoption Departmental MIS (Plan Tier x Industry)
    latest_usage = usage.loc[usage["usage_month"] == latest_month].merge(
        accounts[["account_id", "plan_tier", "industry", "onboarding_completed"]], on="account_id"
    )
    prod_mis = (
        latest_usage.groupby(["plan_tier", "industry"], as_index=False)
        .agg(
            active_accounts=("account_id", "count"),
            onboarded=("onboarding_completed", "sum"),
            licensed_seats=("licensed_seats", "sum"),
            active_seats=("active_seats", "sum"),
            avg_logins=("monthly_logins", "mean"),
            total_api_calls=("api_calls", "sum"),
        )
        .sort_values(["plan_tier", "active_accounts"], ascending=[True, False])
        .reset_index(drop=True)
    )

    # 4. Customer Success Playbook Queue (Top 50 Critical/High)
    cs_queue = watchlist.loc[watchlist["risk_tier"].isin(["Critical", "High"])].head(50).copy()
    cs_queue["recommended_playbook"] = np.where(
        cs_queue["onboarding_completed"] == 0,
        "Day-14 Onboarding Rescue Call",
        np.where(cs_queue["sla_breaches"] > 0, "Support SLA Executive Recovery", "Seat Adoption & Enablement Workshop"),
    )

    wb = Workbook()
    wb.remove(wb.active)

    # Tab 1: MIS_Executive_Flash
    ws_f = wb.create_sheet("MIS_Executive_Flash")
    ws_f.merge_cells("A1:E1")
    ws_f["A1"] = f"CloudPulse Automated Departmental MIS Flash — Period {latest_month}"
    ws_f["A1"].fill = NAVY
    ws_f["A1"].font = FONT_TITLE
    ws_f.row_dimensions[1].height = 28

    latest_wf = waterfall.iloc[-1]
    past_due_latest = float(fin_bill.loc[(fin_bill["billing_month"] == latest_month) & (fin_bill["payment_status"] == "Past Due"), "billed_usd"].sum())
    latest_sla_breach_pct = float(weekly_sla["sla_breaches"].iloc[-1] / weekly_sla["tickets"].iloc[-1])

    flash = [
        ("Department / MIS KPI", "Actual Value", "Target / SLA", "Automated Status", "Owner"),
        ("Finance: Ending ARR Run-Rate", float(latest_wf["ending_arr"]), 4500000.0, "=IF(B3>=C3,\"ON TRACK\",\"BELOW TARGET\")", "Finance"),
        ("Finance: Latest Month Past-Due Billed", past_due_latest, 15000.0, "=IF(B4<=C4,\"OK\",\"COLLECTIONS ALERT\")", "Finance / AR"),
        ("Support: Latest Week SLA Breach Rate", latest_sla_breach_pct, 0.05, "=IF(B5<=C5,\"WITHIN SLA\",\"SLA BREACH ALERT\")", "Customer Support"),
        ("Product: Latest Month Seat Utilization", "=SUM(Dept_Product_Adoption_MIS!E2:E16)/SUM(Dept_Product_Adoption_MIS!D2:D16)", 0.65, "=IF(B6>=C6,\"HEALTHY\",\"LOW ADOPTION\")", "Product"),
        ("Customer Success: Critical/High At-Risk ARR", float(cs_queue["at_risk_arr"].sum()), 200000.0, "=IF(B7<=C7,\"OK\",\"INTERVENE\")", "Customer Success"),
    ]
    for r_i, rv in enumerate(flash, 2):
        for c_i, val in enumerate(rv, 1):
            cell = ws_f.cell(row=r_i, column=c_i, value=val)
            cell.border = BORDER
            cell.font = FONT_BOLD if c_i == 1 else FONT_BODY
            if r_i in (3, 4, 7) and c_i in (2, 3):
                cell.number_format = "$#,##0"
            elif r_i in (5, 6) and c_i in (2, 3):
                cell.number_format = "0.0%"
    style_hdr(ws_f, 2, 5)
    auto_fit(ws_f, 16, 36)

    # Tab 2: Weekly_Support_SLA_MIS
    ws_s = wb.create_sheet("Weekly_Support_SLA_MIS")
    ws_s.freeze_panes = "A2"
    s_hdr = ["ISO Week", "Tickets", "SLA Breaches", "SLA Breach %", "Avg First Response (Hrs)", "Avg Resolution (Hrs)", "Avg CSAT", "WoW Ticket Change %"]
    for c, h in enumerate(s_hdr, 1):
        ws_s.cell(row=1, column=c, value=h)
    style_hdr(ws_s, 1, len(s_hdr))
    for i, row in weekly_sla.iterrows():
        r = i + 2
        wow = f"=(B{r}-B{r-1})/B{r-1}" if i > 0 else None
        vals = [row["iso_week"], int(row["tickets"]), int(row["sla_breaches"]), f"=C{r}/B{r}", round(row["avg_first_response_hrs"], 2), round(row["avg_resolution_hrs"], 2), round(row["avg_csat"], 2) if pd.notna(row["avg_csat"]) else None, wow]
        fmts = [None, "#,##0", "#,##0", "0.0%", "0.00", "0.00", "0.00", "0.0%"]
        for c, (val, fmt) in enumerate(zip(vals, fmts), 1):
            cell = ws_s.cell(row=r, column=c, value=val)
            cell.border = BORDER
            cell.font = FONT_BODY
            if fmt:
                cell.number_format = fmt
    auto_fit(ws_s)

    # Tab 3: Dept_Finance_Billing_MIS
    ws_b = wb.create_sheet("Dept_Finance_Billing_MIS")
    ws_b.freeze_panes = "A2"
    b_hdr = ["Billing Month", "Payment Status", "Invoices", "MRR ($)", "Billed Amount ($)"]
    for c, h in enumerate(b_hdr, 1):
        ws_b.cell(row=1, column=c, value=h)
    style_hdr(ws_b, 1, len(b_hdr))
    for i, row in fin_bill.iterrows():
        r = i + 2
        vals = [row["billing_month"], row["payment_status"], int(row["invoices"]), round(row["mrr_usd"], 2), round(row["billed_usd"], 2)]
        fmts = [None, None, "#,##0", "$#,##0.00", "$#,##0.00"]
        for c, (val, fmt) in enumerate(zip(vals, fmts), 1):
            cell = ws_b.cell(row=r, column=c, value=val)
            cell.border = BORDER
            cell.font = FONT_BODY
            if fmt:
                cell.number_format = fmt
            if row["payment_status"] == "Past Due":
                cell.fill = ALERT_FILL
    auto_fit(ws_b)

    # Tab 4: Dept_Product_Adoption_MIS
    ws_p = wb.create_sheet("Dept_Product_Adoption_MIS")
    ws_p.freeze_panes = "A2"
    p_hdr = ["Plan Tier", "Industry", "Active Accounts", "Licensed Seats", "Active Seats", "Seat Utilization %", "Onboarding %", "Avg Monthly Logins", "Total API Calls"]
    for c, h in enumerate(p_hdr, 1):
        ws_p.cell(row=1, column=c, value=h)
    style_hdr(ws_p, 1, len(p_hdr))
    for i, row in prod_mis.iterrows():
        r = i + 2
        vals = [row["plan_tier"], row["industry"], int(row["active_accounts"]), int(row["licensed_seats"]), int(row["active_seats"]), f"=E{r}/D{r}", round(row["onboarded"] / row["active_accounts"], 4), round(row["avg_logins"], 1), int(row["total_api_calls"])]
        fmts = [None, None, "#,##0", "#,##0", "#,##0", "0.0%", "0.0%", "0.0", "#,##0"]
        for c, (val, fmt) in enumerate(zip(vals, fmts), 1):
            cell = ws_p.cell(row=r, column=c, value=val)
            cell.border = BORDER
            cell.font = FONT_BODY
            if fmt:
                cell.number_format = fmt
    auto_fit(ws_p)

    # Tab 5: Dept_Customer_Success_MIS
    ws_cs = wb.create_sheet("Dept_Customer_Success_MIS")
    ws_cs.freeze_panes = "A2"
    cs_hdr = ["Account ID", "Company", "Plan Tier", "Industry", "At-Risk ARR ($)", "Seat Util %", "SLA Breaches", "Risk Score", "Risk Tier", "Automated Playbook Action"]
    for c, h in enumerate(cs_hdr, 1):
        ws_cs.cell(row=1, column=c, value=h)
    style_hdr(ws_cs, 1, len(cs_hdr))
    for i, (_, row) in enumerate(cs_queue.iterrows()):
        r = i + 2
        vals = [row["account_id"], row["company_name"], row["plan_tier"], row["industry"], float(row["at_risk_arr"]), float(row["avg_seat_utilization"]), int(row["sla_breaches"]), int(row["churn_risk_score"]), row["risk_tier"], row["recommended_playbook"]]
        fmts = [None, None, None, None, "$#,##0", "0.0%", "0", "0", None, None]
        for c, (val, fmt) in enumerate(zip(vals, fmts), 1):
            cell = ws_cs.cell(row=r, column=c, value=val)
            cell.border = BORDER
            cell.font = FONT_BODY
            if fmt:
                cell.number_format = fmt
    auto_fit(ws_cs)

    xl_out = EXCEL_DIR / "Automated_MIS_Departmental_Pack.xlsx"
    wb.save(xl_out)

    # Automated Markdown Briefing
    md = f"""# Automated Cross-Departmental SaaS MIS Briefing — CloudPulse

**Reporting Month:** {latest_month} | **Generated By:** `src/04_automated_mis_reporting.py`

## 1. Department Health Snapshot
- **Finance:** Ending ARR **\${float(latest_wf['ending_arr']):,.2f}** | Past-Due Billed ({latest_month}): **\${past_due_latest:,.2f}**
- **Customer Support (Latest Week {weekly_sla['iso_week'].iloc[-1]}):** {int(weekly_sla['tickets'].iloc[-1])} tickets | SLA Breach Rate: **{latest_sla_breach_pct*100:.1f}%** | Avg CSAT: **{weekly_sla['avg_csat'].iloc[-1]:.2f}**
- **Product Adoption ({latest_month}):** {int(prod_mis['active_seats'].sum()):,} / {int(prod_mis['licensed_seats'].sum()):,} seats active (**{prod_mis['active_seats'].sum()/prod_mis['licensed_seats'].sum()*100:.1f}%** utilization)
- **Customer Success Queue:** Top 50 Critical/High accounts flagged represent **\${cs_queue['at_risk_arr'].sum():,.2f} At-Risk ARR**.

## 2. Automated Playbook Assignment Breakdown (Top 50 Risk Queue)
"""
    for pb, cnt in cs_queue["recommended_playbook"].value_counts().items():
        arr_pb = cs_queue.loc[cs_queue["recommended_playbook"] == pb, "at_risk_arr"].sum()
        md += f"- **{pb}:** {cnt} accounts (\${arr_pb:,.2f} At-Risk ARR)\n"

    md += "\nFull Excel pack saved to `excel/Automated_MIS_Departmental_Pack.xlsx`.\n"
    (REPORTS_DIR / "Automated_MIS_Briefing.md").write_text(md, encoding="utf-8")
    print(f"Generated Project 2 MIS Pack: {xl_out}")


if __name__ == "__main__":
    main()
