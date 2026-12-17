"""
Build Executive Excel Workbook (.xlsx with live formulas, conditional formatting,
and native charts) and Interactive SaaS Revenue & Churn BI Dashboard
for Project 2: CloudPulse B2B SaaS Churn & Unit Economics.
"""

import json
import sqlite3
from pathlib import Path
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "saas_analytics.db"
CLEAN_DIR = BASE_DIR / "data" / "cleaned"
EXCEL_DIR = BASE_DIR / "excel"
DASH_DIR = BASE_DIR / "dashboard"

EXCEL_DIR.mkdir(parents=True, exist_ok=True)
DASH_DIR.mkdir(parents=True, exist_ok=True)

NAVY_FILL = PatternFill("solid", fgColor="0F172A")
HDR_FILL = PatternFill("solid", fgColor="312E81")
CARD_FILL = PatternFill("solid", fgColor="EEF2FF")
ZEBRA_FILL = PatternFill("solid", fgColor="F8FAFC")

FONT_TITLE = Font(name="Calibri", size=15, bold=True, color="FFFFFF")
FONT_SUB = Font(name="Calibri", size=10, italic=True, color="C7D2FE")
FONT_HDR = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
FONT_BOLD = Font(name="Calibri", size=10, bold=True, color="0F172A")
FONT_BODY = Font(name="Calibri", size=10, color="1E293B")
FONT_KPI_VAL = Font(name="Calibri", size=14, bold=True, color="1E1B4B")
FONT_KPI_LBL = Font(name="Calibri", size=9, bold=True, color="4338CA")

THIN_BORDER = Border(
    left=Side(style="thin", color="CBD5E1"),
    right=Side(style="thin", color="CBD5E1"),
    top=Side(style="thin", color="CBD5E1"),
    bottom=Side(style="thin", color="CBD5E1"),
)


def style_header(ws, row_idx: int, n_cols: int) -> None:
    ws.row_dimensions[row_idx].height = 24
    for c in range(1, n_cols + 1):
        cell = ws.cell(row=row_idx, column=c)
        cell.fill = HDR_FILL
        cell.font = FONT_HDR
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER


def auto_fit(ws, min_w: int = 12, max_w: int = 34) -> None:
    for col in ws.columns:
        letter = get_column_letter(col[0].column)
        mx = 0
        for cell in col:
            val = str(cell.value or "")
            if val.startswith("="):
                val = "$1,234,567"
            mx = max(mx, len(val))
        ws.column_dimensions[letter].width = max(min_w, min(max_w, mx + 4))


def build_excel(
    wf: pd.DataFrame,
    unit_econ: pd.DataFrame,
    watchlist: pd.DataFrame,
    cohorts: pd.DataFrame,
    drivers: pd.DataFrame,
) -> Path:
    wb = Workbook()
    wb.remove(wb.active)

    # ------------------------------------------------------------------
    # Tab 1: Executive_SaaS_KPIs
    # ------------------------------------------------------------------
    ws_e = wb.create_sheet("Executive_SaaS_KPIs")
    ws_e.merge_cells("A1:G1")
    ws_e["A1"] = "CloudPulse B2B SaaS — Executive Churn & Unit Economics Summary (2025–2026)"
    ws_e["A1"].fill = NAVY_FILL
    ws_e["A1"].font = FONT_TITLE
    ws_e["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws_e.row_dimensions[1].height = 30

    ws_e.merge_cells("A2:G2")
    ws_e["A2"] = "Formula-linked SaaS financial workbook: KPIs reference MRR_Waterfall_Monthly & High_Risk_Accounts_Watchlist."
    ws_e["A2"].fill = NAVY_FILL
    ws_e["A2"].font = FONT_SUB
    ws_e["A2"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws_e.row_dimensions[2].height = 20

    last_wf = len(wf) + 1
    top_risk = watchlist.loc[watchlist["risk_tier"].isin(["Critical", "High"])].head(150)
    last_risk = len(top_risk) + 1

    cards = [
        ("A", "Latest Ending MRR", f"=MRR_Waterfall_Monthly!G{last_wf}", "$#,##0"),
        ("B", "Latest Ending ARR", "=A5*12", "$#,##0"),
        ("C", "Cumulative New MRR", f"=SUM(MRR_Waterfall_Monthly!B2:B{last_wf})", "$#,##0"),
        ("D", "Cumulative Expansion", f"=SUM(MRR_Waterfall_Monthly!C2:C{last_wf})", "$#,##0"),
        ("E", "Cumulative Churned MRR", f"=SUM(MRR_Waterfall_Monthly!E2:E{last_wf})", "$#,##0;($#,##0);\"-\""),
        ("F", "Active Accounts (Latest)", f"=MRR_Waterfall_Monthly!I{last_wf}", "#,##0"),
        ("G", "At-Risk ARR (Watchlist)", f"=SUM(High_Risk_Watchlist!F2:F{last_risk})", "$#,##0"),
    ]
    ws_e.row_dimensions[4].height = 20
    ws_e.row_dimensions[5].height = 28
    for col_l, lbl, fml, fmt in cards:
        ws_e[f"{col_l}4"] = lbl
        ws_e[f"{col_l}4"].font = FONT_KPI_LBL
        ws_e[f"{col_l}4"].fill = CARD_FILL
        ws_e[f"{col_l}4"].alignment = Alignment(horizontal="center", vertical="center")
        ws_e[f"{col_l}4"].border = THIN_BORDER

        ws_e[f"{col_l}5"] = fml
        ws_e[f"{col_l}5"].font = FONT_KPI_VAL
        ws_e[f"{col_l}5"].fill = CARD_FILL
        ws_e[f"{col_l}5"].number_format = fmt
        ws_e[f"{col_l}5"].alignment = Alignment(horizontal="center", vertical="center")
        ws_e[f"{col_l}5"].border = THIN_BORDER

    # Unit Economics by Plan Tier Table
    ws_e["A7"] = "Plan Tier Unit Economics & Retention Benchmarks (82% SaaS Gross Margin)"
    ws_e["A7"].font = FONT_BOLD

    ue_headers = [
        "Plan Tier",
        "Total Accounts",
        "ARPU (MRR $)",
        "Avg CAC ($)",
        "Monthly Logo Churn %",
        "Net Revenue Retention %",
        "Implied LTV ($)",
        "LTV : CAC Ratio",
        "CAC Payback (Mo)",
    ]
    for c, h in enumerate(ue_headers, 1):
        ws_e.cell(row=8, column=c, value=h)
    style_header(ws_e, 8, len(ue_headers))

    for i, row in unit_econ.reset_index(drop=True).iterrows():
        r = i + 9
        vals = [
            row["plan_tier"],
            int(row["total_accounts"]),
            float(row["arpu_mrr"]),
            float(row["avg_cac"]),
            float(row["monthly_logo_churn_pct"]) / 100.0,
            float(row["net_revenue_retention_pct"]) / 100.0,
            f"=(C{r}*0.82)/E{r}",
            f"=G{r}/D{r}",
            f"=D{r}/(C{r}*0.82)",
        ]
        fmts = [None, "#,##0", "$#,##0.00", "$#,##0.00", "0.00%", "0.00%", "$#,##0", "0.0\"x\"", "0.0"]
        for c, (val, fmt) in enumerate(zip(vals, fmts), 1):
            cell = ws_e.cell(row=r, column=c, value=val)
            cell.font = FONT_BOLD if c == 1 else FONT_BODY
            cell.border = THIN_BORDER
            if fmt:
                cell.number_format = fmt

    # Churn Driver Table below
    ws_e["A14"] = "Churn Rate by Onboarding & Product Seat Utilization"
    ws_e["A14"].font = FONT_BOLD
    drv_headers = ["Onboarding Status", "Seat Utilization Band", "Accounts", "Churned", "Cumulative Churn %", "Avg SLA Breaches", "Avg CSAT"]
    for c, h in enumerate(drv_headers, 1):
        ws_e.cell(row=15, column=c, value=h)
    style_header(ws_e, 15, len(drv_headers))
    for i, row in drivers.reset_index(drop=True).iterrows():
        r = i + 16
        vals = [
            "Completed" if row["onboarding_completed"] == 1 else "Incomplete",
            row["utilization_band"],
            int(row["accounts"]),
            int(row["churned_accounts"]),
            f"=D{r}/C{r}",
            round(float(row["avg_sla_breaches"]), 2),
            round(float(row["avg_csat"]), 2) if pd.notna(row["avg_csat"]) else None,
        ]
        fmts = [None, None, "#,##0", "#,##0", "0.0%", "0.00", "0.00"]
        for c, (val, fmt) in enumerate(zip(vals, fmts), 1):
            cell = ws_e.cell(row=r, column=c, value=val)
            cell.font = FONT_BODY
            cell.border = THIN_BORDER
            if fmt:
                cell.number_format = fmt

    auto_fit(ws_e, min_w=15, max_w=28)

    # ------------------------------------------------------------------
    # Tab 2: MRR_Waterfall_Monthly
    # ------------------------------------------------------------------
    ws_wf = wb.create_sheet("MRR_Waterfall_Monthly")
    ws_wf.freeze_panes = "A2"
    wf_headers = [
        "Billing Month", "New MRR ($)", "Expansion MRR ($)", "Contraction MRR ($)",
        "Churned MRR ($)", "Net New MRR ($)", "Ending MRR ($)", "Ending ARR ($)",
        "Active Accounts", "Churned Accounts"
    ]
    for c, h in enumerate(wf_headers, 1):
        ws_wf.cell(row=1, column=c, value=h)
    style_header(ws_wf, 1, len(wf_headers))

    for i, row in wf.reset_index(drop=True).iterrows():
        r = i + 2
        vals = [
            row["billing_month"],
            float(row["new_mrr"]),
            float(row["expansion_mrr"]),
            float(row["contraction_mrr"]),
            float(row["churned_mrr"]),
            f"=B{r}+C{r}+D{r}+E{r}",
            float(row["ending_mrr"]),
            f"=G{r}*12",
            int(row["active_accounts"]),
            int(row["churned_accounts"]),
        ]
        fmts = [None, "$#,##0", "$#,##0", "$#,##0;($#,##0);\"-\"", "$#,##0;($#,##0);\"-\"", "$#,##0;($#,##0);\"-\"", "$#,##0", "$#,##0", "#,##0", "#,##0"]
        for c, (val, fmt) in enumerate(zip(vals, fmts), 1):
            cell = ws_wf.cell(row=r, column=c, value=val)
            cell.font = FONT_BODY
            cell.border = THIN_BORDER
            if fmt:
                cell.number_format = fmt
            if r % 2 == 1:
                cell.fill = ZEBRA_FILL

    arr_chart = LineChart()
    arr_chart.title = "Ending ARR Trajectory ($)"
    arr_chart.style = 10
    arr_chart.add_data(Reference(ws_wf, min_col=8, max_col=8, min_row=1, max_row=len(wf) + 1), titles_from_data=True)
    arr_chart.set_categories(Reference(ws_wf, min_col=1, min_row=2, max_row=len(wf) + 1))
    arr_chart.width = 18
    arr_chart.height = 9
    ws_wf.add_chart(arr_chart, "L2")
    auto_fit(ws_wf)

    # ------------------------------------------------------------------
    # Tab 3: High_Risk_Watchlist
    # ------------------------------------------------------------------
    ws_w = wb.create_sheet("High_Risk_Watchlist")
    ws_w.freeze_panes = "A2"
    w_headers = [
        "Account ID", "Company", "Plan Tier", "Industry", "Latest MRR ($)",
        "At-Risk ARR ($)", "Onboarded", "Avg Seat Util %", "SLA Breaches",
        "Avg CSAT", "Risk Score", "Risk Tier"
    ]
    for c, h in enumerate(w_headers, 1):
        ws_w.cell(row=1, column=c, value=h)
    style_header(ws_w, 1, len(w_headers))

    for i, row in top_risk.reset_index(drop=True).iterrows():
        r = i + 2
        vals = [
            row["account_id"], row["company_name"], row["plan_tier"], row["industry"],
            float(row["latest_mrr"]), f"=E{r}*12",
            "Yes" if row["onboarding_completed"] == 1 else "No",
            float(row["avg_seat_utilization"]),
            int(row["sla_breaches"]),
            float(row["avg_csat"]) if pd.notna(row["avg_csat"]) else None,
            int(row["churn_risk_score"]),
            row["risk_tier"],
        ]
        fmts = [None, None, None, None, "$#,##0", "$#,##0", None, "0.0%", "#,##0", "0.00", "0", None]
        for c, (val, fmt) in enumerate(zip(vals, fmts), 1):
            cell = ws_w.cell(row=r, column=c, value=val)
            cell.font = FONT_BODY
            cell.border = THIN_BORDER
            if fmt:
                cell.number_format = fmt
    ws_w.conditional_formatting.add(
        f"K2:K{len(top_risk)+1}",
        ColorScaleRule(start_type="min", start_color="FEF9C3", end_type="max", end_color="FEE2E2"),
    )
    auto_fit(ws_w)

    # ------------------------------------------------------------------
    # Tab 4: Cohort_Retention_Matrix
    # ------------------------------------------------------------------
    ws_c = wb.create_sheet("Cohort_Retention_Matrix")
    ws_c.cell(row=1, column=1, value="Signup Cohort")
    for c_idx, col_n in enumerate(cohorts.columns, 2):
        ws_c.cell(row=1, column=c_idx, value=f"M+{col_n}")
    style_header(ws_c, 1, len(cohorts.columns) + 1)
    for r_idx, (m, vals) in enumerate(cohorts.iterrows(), 2):
        ws_c.cell(row=r_idx, column=1, value=m).font = FONT_BOLD
        ws_c.cell(row=r_idx, column=1).border = THIN_BORDER
        for c_idx, val in enumerate(vals, 2):
            cell = ws_c.cell(row=r_idx, column=c_idx, value=float(val) if val > 0 else None)
            cell.number_format = "0.0%"
            cell.font = FONT_BODY
            cell.border = THIN_BORDER
    auto_fit(ws_c, min_w=10, max_w=16)

    # ------------------------------------------------------------------
    # Tab 5: Data_Dictionary
    # ------------------------------------------------------------------
    ws_d = wb.create_sheet("Data_Dictionary")
    dd = [
        ("Metric / Field", "Definition", "Formula"),
        ("MRR / ARR", "Monthly Recurring Revenue and Annualized Run Rate", "ARR = Ending MRR * 12"),
        ("Net New MRR", "Net monthly recurring revenue change", "New + Expansion + Contraction + Churned"),
        ("NRR %", "Net Revenue Retention including expansion & churn", "(Starting + Expansion - Contraction - Churn) / Starting"),
        ("Monthly Logo Churn %", "Share of active accounts cancelling in a month", "Churned Accounts / Active Account-Months"),
        ("Implied LTV", "Customer Lifetime Value using 82% SaaS gross margin", "(ARPU * 0.82) / Monthly Logo Churn Rate"),
        ("CAC Payback", "Months of gross profit needed to recover CAC", "Avg CAC / (ARPU * 0.82)"),
        ("Churn Risk Score", "Composite 0-100 health score from onboarding, seat util & SLA", "35 (no onboard) + 35 (util<35%) + 15*SLA breaches"),
    ]
    for r_idx, row_v in enumerate(dd, 1):
        for c_idx, val in enumerate(row_v, 1):
            cell = ws_d.cell(row=r_idx, column=c_idx, value=val)
            cell.font = FONT_BODY
            cell.border = THIN_BORDER
    style_header(ws_d, 1, 3)
    auto_fit(ws_d, min_w=18, max_w=55)

    out_path = EXCEL_DIR / "SaaS_KPI_and_Unit_Economics.xlsx"
    wb.save(out_path)
    return out_path


def build_dashboard(
    health: pd.DataFrame,
    wf: pd.DataFrame,
    unit_econ: pd.DataFrame,
    watchlist: pd.DataFrame,
    cohorts: pd.DataFrame,
) -> Path:
    # Compact payload for interactive filtering by Plan Tier & Industry
    acct_summary = (
        health.groupby(["plan_tier", "industry", "onboarding_completed"], as_index=False)
        .agg(
            accounts=("account_id", "count"),
            churned=("is_churned", "sum"),
            active_mrr=("latest_mrr", "sum"),
            avg_cac=("cac_usd", "mean"),
            avg_util=("avg_seat_utilization", "mean"),
            sla_breaches=("sla_breaches", "sum"),
        )
    )
    top_watchlist = watchlist.head(60)[
        ["account_id", "company_name", "plan_tier", "industry", "latest_mrr", "at_risk_arr", "onboarding_completed", "avg_seat_utilization", "sla_breaches", "churn_risk_score", "risk_tier"]
    ]

    payload = {
        "accounts": acct_summary.round(4).to_dict(orient="records"),
        "waterfall": wf.round(2).to_dict(orient="records"),
        "unit_econ": unit_econ.round(2).to_dict(orient="records"),
        "watchlist": top_watchlist.round(4).to_dict(orient="records"),
        "cohorts": {
            "months": list(cohorts.index),
            "cols": [f"M+{c}" for c in cohorts.columns],
            "values": (cohorts.values * 100).round(1).tolist(),
        },
    }

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>CloudPulse SaaS — Churn, MRR Waterfall & Unit Economics BI Dashboard</title>
  <style>
    :root {{
      --bg: #090d1a; --panel: #111827; --panel2: #1e293b; --border: #334155;
      --text: #f8fafc; --muted: #94a3b8; --indigo: #6366f1; --teal: #14b8a6;
      --rose: #f43f5e; --amber: #f59e0b;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ font-family: 'Segoe UI', system-ui, sans-serif; background: var(--bg); color: var(--text); padding: 20px 24px 40px; }}
    .topbar {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 14px; border-bottom: 1px solid var(--border); padding-bottom: 16px; margin-bottom: 18px; }}
    .brand h1 {{ font-size: 1.38rem; font-weight: 700; }}
    .brand p {{ font-size: 0.84rem; color: var(--muted); margin-top: 2px; }}
    .slicers {{ display: flex; flex-wrap: wrap; gap: 10px; align-items: flex-end; }}
    .sg {{ display: flex; flex-direction: column; gap: 4px; }}
    .sg label {{ font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); }}
    select, button {{ background: var(--panel2); color: var(--text); border: 1px solid var(--border); border-radius: 8px; padding: 7px 12px; font-size: 0.84rem; cursor: pointer; }}
    button.btn {{ background: var(--indigo); border-color: var(--indigo); font-weight: 600; }}
    .kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 14px; margin-bottom: 18px; }}
    .kpi {{ background: var(--panel); border: 1px solid var(--border); border-radius: 12px; padding: 14px 16px; border-top: 3px solid var(--indigo); }}
    .kpi.teal {{ border-top-color: var(--teal); }}
    .kpi.rose {{ border-top-color: var(--rose); }}
    .kpi.amber {{ border-top-color: var(--amber); }}
    .kpi .lbl {{ font-size: 0.73rem; text-transform: uppercase; letter-spacing: 0.05em; color: var(--muted); }}
    .kpi .val {{ font-size: 1.5rem; font-weight: 700; margin: 6px 0 4px; }}
    .kpi .sub {{ font-size: 0.78rem; color: var(--muted); }}
    .grid2 {{ display: grid; grid-template-columns: 1.35fr 1fr; gap: 16px; margin-bottom: 16px; }}
    @media (max-width: 1050px) {{ .grid2 {{ grid-template-columns: 1fr; }} }}
    .panel {{ background: var(--panel); border: 1px solid var(--border); border-radius: 12px; padding: 16px 18px; }}
    .ph {{ display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 12px; }}
    .pt {{ font-size: 0.98rem; font-weight: 600; }}
    .ps {{ font-size: 0.78rem; color: var(--muted); }}
    svg {{ width: 100%; height: auto; display: block; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.81rem; }}
    th, td {{ padding: 8px 9px; border-bottom: 1px solid var(--border); text-align: left; }}
    th {{ color: var(--muted); font-size: 0.73rem; text-transform: uppercase; }}
    td.num, th.num {{ text-align: right; }}
    .pill {{ display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 0.71rem; font-weight: 600; }}
    .pill.crit {{ background: rgba(244,63,94,0.2); color: #fb7185; }}
    .pill.high {{ background: rgba(245,158,11,0.2); color: #fbbf24; }}
    .pill.ok {{ background: rgba(20,184,166,0.2); color: #2dd4bf; }}
    .hm-cell {{ text-align: center; font-size: 0.73rem; font-weight: 600; border-radius: 4px; padding: 4px 3px; }}
  </style>
</head>
<body>
  <div class="topbar">
    <div class="brand">
      <h1>CloudPulse B2B SaaS — Churn, MRR Waterfall & Unit Economics Dashboard</h1>
      <p>2,200 B2B Accounts | Monthly Billing, Product Usage Telemetry & Support SLA Analytics (2025–2026)</p>
    </div>
    <div class="slicers">
      <div class="sg"><label>Plan Tier</label><select id="fTier"><option value="ALL">All Tiers</option></select></div>
      <div class="sg"><label>Industry</label><select id="fInd"><option value="ALL">All Industries</option></select></div>
      <div class="sg"><label>Onboarding</label><select id="fOnb"><option value="ALL">All</option><option value="1">Completed</option><option value="0">Incomplete</option></select></div>
      <button class="btn" onclick="resetAll()">Reset</button>
    </div>
  </div>

  <div class="kpi-grid" id="kpis"></div>

  <div class="grid2">
    <div class="panel">
      <div class="ph"><div class="pt">Company MRR Waterfall & Ending ARR ($M)</div><div class="ps">Indigo = New | Teal = Expansion | Rose = Churn | Line = ARR</div></div>
      <svg id="wfSvg" viewBox="0 0 760 275"></svg>
    </div>
    <div class="panel">
      <div class="ph"><div class="pt">Unit Economics by Plan Tier</div><div class="ps">LTV (82% GM), CAC, Payback & NRR</div></div>
      <div id="ueWrap"></div>
    </div>
  </div>

  <div class="grid2">
    <div class="panel">
      <div class="ph"><div class="pt">Active High-Risk Accounts Watchlist (Filtered)</div><div class="ps">Sorted by Churn Risk Score & At-Risk ARR</div></div>
      <div style="max-height:330px; overflow-y:auto;">
        <table>
          <thead><tr><th>Account</th><th>Tier</th><th>Industry</th><th class="num">At-Risk ARR</th><th class="num">Seat Util</th><th class="num">SLA</th><th>Risk</th></tr></thead>
          <tbody id="watchBody"></tbody>
        </table>
      </div>
    </div>
    <div class="panel">
      <div class="ph"><div class="pt">2025 SaaS Account Logo Retention Heatmap (%)</div><div class="ps">M+1 to M+11 Cohort Survival</div></div>
      <div style="overflow-x:auto;" id="cohWrap"></div>
    </div>
  </div>

<script>
const DATA = {json.dumps(payload)};
const fmtUSD = v => "$" + Math.round(v).toLocaleString("en-US");

function init() {{
  const uniq = k => [...new Set(DATA.accounts.map(x => x[k]))].sort();
  uniq("plan_tier").forEach(v => document.getElementById("fTier").insertAdjacentHTML("beforeend", `<option value="${{v}}">${{v}}</option>`));
  uniq("industry").forEach(v => document.getElementById("fInd").insertAdjacentHTML("beforeend", `<option value="${{v}}">${{v}}</option>`));
  ["fTier", "fInd", "fOnb"].forEach(id => document.getElementById(id).addEventListener("change", render));
}}

function resetAll() {{
  ["fTier", "fInd", "fOnb"].forEach(id => document.getElementById(id).value = "ALL");
  render();
}}

function render() {{
  const tier = document.getElementById("fTier").value;
  const ind = document.getElementById("fInd").value;
  const onb = document.getElementById("fOnb").value;

  const rows = DATA.accounts.filter(d =>
    (tier === "ALL" || d.plan_tier === tier) &&
    (ind === "ALL" || d.industry === ind) &&
    (onb === "ALL" || String(d.onboarding_completed) === onb)
  );

  const sum = k => rows.reduce((a, b) => a + b[k], 0);
  const totAcc = sum("accounts");
  const churned = sum("churned");
  const activeAcc = totAcc - churned;
  const mrr = sum("active_mrr");
  const arr = mrr * 12;
  const churnRate = totAcc > 0 ? (churned / totAcc * 100) : 0;
  const avgUtil = totAcc > 0 ? (rows.reduce((a, b) => a + b.avg_util * b.accounts, 0) / totAcc * 100) : 0;
  const slaBreaches = sum("sla_breaches");

  const filtWatch = DATA.watchlist.filter(w =>
    (tier === "ALL" || w.plan_tier === tier) &&
    (ind === "ALL" || w.industry === ind) &&
    (onb === "ALL" || String(w.onboarding_completed) === onb)
  );
  const atRiskArr = filtWatch.filter(w => w.risk_tier === "Critical" || w.risk_tier === "High").reduce((a, b) => a + b.at_risk_arr, 0);

  document.getElementById("kpis").innerHTML = `
    <div class="kpi"><div class="lbl">Active MRR (Filtered)</div><div class="val">${{fmtUSD(mrr)}}</div><div class="sub">ARR: ${{fmtUSD(arr)}}</div></div>
    <div class="kpi teal"><div class="lbl">Active Accounts</div><div class="val">${{activeAcc.toLocaleString()}}</div><div class="sub">${{totAcc.toLocaleString()}} total cohort</div></div>
    <div class="kpi rose"><div class="lbl">Cumulative Churn</div><div class="val">${{churnRate.toFixed(1)}}%</div><div class="sub">${{churned.toLocaleString()}} churned logos</div></div>
    <div class="kpi amber"><div class="lbl">Avg Seat Utilization</div><div class="val">${{avgUtil.toFixed(1)}}%</div><div class="sub">${{slaBreaches.toLocaleString()}} total SLA breaches</div></div>
    <div class="kpi rose"><div class="lbl">Top Watchlist At-Risk ARR</div><div class="val">${{fmtUSD(atRiskArr)}}</div><div class="sub">${{filtWatch.filter(w => w.risk_tier === "Critical" || w.risk_tier === "High").length}} Critical/High accounts</div></div>
  `;

  document.getElementById("watchBody").innerHTML = filtWatch.slice(0, 30).map(w => `
    <tr>
      <td><strong>${{w.account_id}}</strong></td>
      <td>${{w.plan_tier}}</td>
      <td>${{w.industry}}</td>
      <td class="num">${{fmtUSD(w.at_risk_arr)}}</td>
      <td class="num">${{(w.avg_seat_utilization * 100).toFixed(0)}}%</td>
      <td class="num">${{w.sla_breaches}}</td>
      <td><span class="pill ${{w.risk_tier === 'Critical' ? 'crit' : (w.risk_tier === 'High' ? 'high' : 'ok')}}">${{w.risk_tier}} (${{w.churn_risk_score}})</span></td>
    </tr>
  `).join("");
}}

function renderStatic() {{
  // Waterfall SVG
  const wf = DATA.waterfall;
  const svg = document.getElementById("wfSvg");
  const W = 760, H = 275, pL = 58, pR = 54, pT = 20, pB = 45;
  const pW = W - pL - pR, pH = H - pT - pB;
  const maxPos = Math.max(...wf.map(d => d.new_mrr + d.expansion_mrr)) * 1.15;
  const maxNeg = Math.min(...wf.map(d => d.churned_mrr + d.contraction_mrr)) * 1.15;
  const zeroY = pT + (maxPos / (maxPos - maxNeg)) * pH;
  const scaleY = v => zeroY - (v / (maxPos - maxNeg)) * pH;
  const maxARR = Math.max(...wf.map(d => d.ending_arr)) * 1.1;
  const step = pW / wf.length, bw = Math.max(8, step * 0.54);

  let out = `<line x1="${{pL}}" y1="${{zeroY}}" x2="${{W-pR}}" y2="${{zeroY}}" stroke="#64748b" stroke-width="1.2"/>`;
  let arrPts = [];
  wf.forEach((d, i) => {{
    const cx = pL + i * step + step / 2;
    const yNew = scaleY(d.new_mrr);
    out += `<rect x="${{cx-bw/2}}" y="${{yNew}}" width="${{bw}}" height="${{zeroY-yNew}}" fill="#6366f1" opacity="0.88"><title>${{d.billing_month}} New: ${{fmtUSD(d.new_mrr)}} | Exp: ${{fmtUSD(d.expansion_mrr)}} | Churn: ${{fmtUSD(d.churned_mrr)}} | ARR: ${{fmtUSD(d.ending_arr)}}</title></rect>`;
    const yExp = scaleY(d.new_mrr + d.expansion_mrr);
    out += `<rect x="${{cx-bw/2}}" y="${{yExp}}" width="${{bw}}" height="${{yNew-yExp}}" fill="#14b8a6" opacity="0.9"/>`;
    const yCh = scaleY(d.churned_mrr);
    out += `<rect x="${{cx-bw/2}}" y="${{zeroY}}" width="${{bw}}" height="${{yCh-zeroY}}" fill="#f43f5e" opacity="0.9"/>`;

    const yArr = pT + pH - (d.ending_arr / maxARR) * pH;
    arrPts.push(`${{cx}},${{yArr}}`);
    if (i % 2 === 0) out += `<text x="${{cx}}" y="${{H-16}}" text-anchor="middle" fill="#94a3b8" font-size="9.5" transform="rotate(-30 ${{cx}},${{H-16}})">${{d.billing_month.slice(2)}}</text>`;
  }});
  out += `<polyline fill="none" stroke="#f59e0b" stroke-width="2.4" points="${{arrPts.join(' ')}}"/>`;
  out += `<text x="${{W-pR+6}}" y="${{pT+10}}" fill="#f59e0b" font-size="10">$${{(maxARR/1e6).toFixed(1)}}M ARR</text>`;
  svg.innerHTML = out;

  document.getElementById("ueWrap").innerHTML = `
    <table>
      <thead><tr><th>Plan Tier</th><th class="num">ARPU</th><th class="num">CAC</th><th class="num">Churn %</th><th class="num">NRR %</th><th class="num">LTV</th><th class="num">LTV:CAC</th><th class="num">Payback</th></tr></thead>
      <tbody>
        ${{DATA.unit_econ.map(u => `<tr>
          <td><strong>${{u.plan_tier}}</strong></td>
          <td class="num">${{fmtUSD(u.arpu_mrr)}}</td>
          <td class="num">${{fmtUSD(u.avg_cac)}}</td>
          <td class="num">${{u.monthly_logo_churn_pct.toFixed(2)}}%</td>
          <td class="num"><span class="pill ${{u.net_revenue_retention_pct >= 100 ? 'ok' : 'crit'}}">${{u.net_revenue_retention_pct.toFixed(2)}}%</span></td>
          <td class="num">${{fmtUSD(u.implied_ltv_usd)}}</td>
          <td class="num"><strong>${{u.ltv_to_cac_ratio.toFixed(1)}}x</strong></td>
          <td class="num">${{u.cac_payback_months.toFixed(1)}}m</td>
        </tr>`).join("")}}
      </tbody>
    </table>
  `;

  const c = DATA.cohorts;
  let ch = `<table><thead><tr><th>Cohort</th>${{c.cols.map(x => `<th class="num">${{x}}</th>`).join("")}}</tr></thead><tbody>`;
  c.months.forEach((m, i) => {{
    ch += `<tr><td><strong>${{m}}</strong></td>`;
    c.values[i].forEach(v => {{
      if (v <= 0) {{ ch += `<td class="num" style="color:#475569">-</td>`; return; }}
      const alpha = Math.min(0.88, Math.max(0.15, v / 100));
      ch += `<td><div class="hm-cell" style="background:rgba(99,102,241,${{alpha}})">${{v.toFixed(0)}}%</div></td>`;
    }});
    ch += `</tr>`;
  }});
  ch += `</tbody></table>`;
  document.getElementById("cohWrap").innerHTML = ch;
}}

init();
renderStatic();
render();
</script>
</body>
</html>"""
    out = DASH_DIR / "index.html"
    out.write_text(html, encoding="utf-8")
    return out


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    try:
        health = pd.read_sql_query("SELECT * FROM vw_account_health_latest", conn)
    finally:
        conn.close()

    wf = pd.read_csv(CLEAN_DIR / "mrr_waterfall_monthly.csv")
    unit_econ = pd.read_csv(CLEAN_DIR / "tier_unit_economics.csv")
    drivers = pd.read_csv(CLEAN_DIR / "churn_driver_summary.csv")
    watchlist = pd.read_csv(CLEAN_DIR / "account_risk_watchlist.csv")
    cohorts = pd.read_csv(CLEAN_DIR / "saas_cohort_retention.csv", index_col=0)

    xl_path = build_excel(wf, unit_econ, watchlist, cohorts, drivers)
    dash_path = build_dashboard(health, wf, unit_econ, watchlist, cohorts)
    print(f"Built SaaS Excel workbook: {xl_path}")
    print(f"Built SaaS Interactive Dashboard: {dash_path}")


if __name__ == "__main__":
    main()
