"""
Automated Daily, Weekly & Cross-Departmental MIS Reporting Pack
for Project 1: NovaCart Omnichannel Retail Intelligence.

Outputs:
- excel/Automated_MIS_Departmental_Pack.xlsx (Daily Flash, Weekly WoW, Finance, Ops & Marketing MIS)
- reports/Automated_MIS_Briefing.md (Automated management exception summary)
"""

import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "retail_analytics.db"
EXCEL_DIR = BASE_DIR / "excel"
REPORTS_DIR = BASE_DIR / "reports"

NAVY = PatternFill("solid", fgColor="0F172A")
HDR = PatternFill("solid", fgColor="1E293B")
CARD = PatternFill("solid", fgColor="F1F5F9")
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


def auto_fit(ws, min_w: int = 12, max_w: int = 34) -> None:
    for col in ws.columns:
        letter = get_column_letter(col[0].column)
        mx = max((len("$123,456.78") if str(c.value or "").startswith("=") else len(str(c.value or ""))) for c in col)
        ws.column_dimensions[letter].width = max(min_w, min(max_w, mx + 4))


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    try:
        orders = pd.read_sql_query("SELECT * FROM vw_order_enriched", conn)
        targets = pd.read_sql_query("SELECT * FROM fact_monthly_targets", conn)
        customers = pd.read_sql_query("SELECT * FROM dim_customers", conn)
    finally:
        conn.close()

    orders["order_dt"] = pd.to_datetime(orders["order_date"])
    latest_date = orders["order_dt"].max()
    latest_month = latest_date.strftime("%Y-%m")

    # 1. Daily Flash (last 30 active days)
    cutoff_30 = latest_date - pd.Timedelta(days=29)
    daily = (
        orders.loc[orders["order_dt"] >= cutoff_30]
        .groupby("order_date", as_index=False)
        .agg(
            orders=("order_id", "count"),
            returned=("is_returned", "sum"),
            gross_revenue=("gross_revenue", "sum"),
            net_revenue=("net_revenue", "sum"),
            net_profit=("net_profit", "sum"),
            avg_delivery_days=("delivery_days", "mean"),
        )
        .sort_values("order_date")
        .reset_index(drop=True)
    )

    # 2. Weekly WoW Tracker (last 16 weeks)
    orders["iso_week"] = orders["order_dt"].dt.strftime("%Y-W%V")
    weekly = (
        orders.groupby("iso_week", as_index=False)
        .agg(
            orders=("order_id", "count"),
            returned=("is_returned", "sum"),
            net_revenue=("net_revenue", "sum"),
            net_profit=("net_profit", "sum"),
            avg_delivery_days=("delivery_days", "mean"),
        )
        .sort_values("iso_week")
        .tail(16)
        .reset_index(drop=True)
    )

    # 3. Departmental Finance & Operations MIS
    dept_ops = (
        orders.groupby(["region", "sales_channel"], as_index=False)
        .agg(
            orders=("order_id", "count"),
            returned=("is_returned", "sum"),
            net_revenue=("net_revenue", "sum"),
            channel_fee=("channel_fee", "sum"),
            shipping_cost=("shipping_cost", "sum"),
            net_profit=("net_profit", "sum"),
            avg_delivery_days=("delivery_days", "mean"),
            delayed_orders=("delivery_days", lambda s: int((s >= 8).sum())),
        )
        .sort_values(["region", "net_revenue"], ascending=[True, False])
        .reset_index(drop=True)
    )

    # 4. Marketing & CRM Departmental MIS
    cust_rev = (
        orders.groupby("customer_id", as_index=False)
        .agg(orders=("order_id", "count"), net_revenue=("net_revenue", "sum"), net_profit=("net_profit", "sum"))
    )
    mkt_df = customers.merge(cust_rev, on="customer_id", how="left").fillna(0)
    dept_mkt = (
        mkt_df.groupby("acquisition_channel", as_index=False)
        .agg(
            acquired_customers=("customer_id", "count"),
            total_cac=("acquisition_cost", "sum"),
            total_orders=("orders", "sum"),
            total_net_revenue=("net_revenue", "sum"),
            total_net_profit=("net_profit", "sum"),
        )
        .sort_values("total_net_revenue", ascending=False)
        .reset_index(drop=True)
    )

    # MTD & Exception Metrics
    mtd_orders = orders.loc[orders["order_month"] == latest_month]
    mtd_rev = float(mtd_orders["net_revenue"].sum())
    mtd_target = float(targets.loc[targets["target_month"] == latest_month, "revenue_target"].sum())
    last_7_rev = float(daily.tail(7)["net_revenue"].sum())
    prev_7_rev = float(daily.iloc[-14:-7]["net_revenue"].sum()) if len(daily) >= 14 else 0.0
    wow_7d_pct = ((last_7_rev - prev_7_rev) / prev_7_rev * 100) if prev_7_rev > 0 else 0.0

    # Build Excel MIS Pack
    wb = Workbook()
    wb.remove(wb.active)

    # Tab 1: MIS_Executive_Flash
    ws_f = wb.create_sheet("MIS_Executive_Flash")
    ws_f.merge_cells("A1:F1")
    ws_f["A1"] = f"NovaCart Automated MIS Flash Report — Snapshot as of {latest_date.strftime('%Y-%m-%d')}"
    ws_f["A1"].fill = NAVY
    ws_f["A1"].font = FONT_TITLE
    ws_f.row_dimensions[1].height = 28

    flash_rows = [
        ("MIS Cadence / KPI", "Actual Value", "Benchmark / Target", "Variance / Status", "Owner Department"),
        ("Latest Month Net Revenue (MTD)", mtd_rev, mtd_target, "=IF(B3>=C3,\"ON TARGET\",\"BELOW TARGET\")", "Finance & Sales"),
        ("Last 7-Day Net Revenue vs Prior 7D", last_7_rev, prev_7_rev, "=(B4-C4)/C4", "Sales & Growth"),
        ("30-Day Avg Return Rate", "=AVERAGE(Daily_MIS_Flash!F2:F31)", 0.08, "=IF(B5<=C5,\"OK\",\"BREACH (>8%)\")", "Operations / Logistics"),
        ("Latest Week Net Margin %", f"=Weekly_MIS_WoW!F{len(weekly)+1}", 0.28, "=IF(B6>=C6,\"OK\",\"MARGIN ALERT\")", "Finance"),
    ]
    fmts_f = [None, "$#,##0", "$#,##0", None, None]
    for r_i, row_v in enumerate(flash_rows, 2):
        for c_i, val in enumerate(row_v, 1):
            cell = ws_f.cell(row=r_i, column=c_i, value=val)
            cell.border = BORDER
            cell.font = FONT_BOLD if c_i == 1 else FONT_BODY
            if r_i in (3, 4) and c_i in (2, 3):
                cell.number_format = "$#,##0"
            elif r_i == 4 and c_i == 4:
                cell.number_format = "0.0%"
            elif r_i in (5, 6) and c_i in (2, 3):
                cell.number_format = "0.0%"
    style_hdr(ws_f, 2, 5)

    # Automated Departmental Exception Alerts
    ws_f["A8"] = "Automated MIS Threshold Alerts (Region x Channel)"
    ws_f["A8"].font = FONT_BOLD
    al_hdr = ["Region", "Sales Channel", "Return Rate", "Delayed Ship % (>=8d)", "Net Margin %", "Automated Action Flag"]
    for c_i, h in enumerate(al_hdr, 1):
        ws_f.cell(row=9, column=c_i, value=h)
    style_hdr(ws_f, 9, len(al_hdr))

    for idx, row in dept_ops.iterrows():
        r = idx + 10
        ret_r = row["returned"] / row["orders"]
        del_r = row["delayed_orders"] / row["orders"]
        mgn_r = row["net_profit"] / row["net_revenue"] if row["net_revenue"] > 0 else 0
        flag = "ESCALATE: High Return & Low Margin" if (ret_r > 0.08 and mgn_r < 0.20) else ("ALERT: SLA/Return Breach" if (ret_r > 0.08 or del_r > 0.20) else ("WARN: Margin <20%" if mgn_r < 0.20 else "Healthy"))
        vals = [row["region"], row["sales_channel"], ret_r, del_r, mgn_r, flag]
        for c_i, val in enumerate(vals, 1):
            cell = ws_f.cell(row=r, column=c_i, value=val)
            cell.border = BORDER
            cell.font = FONT_BODY
            if c_i in (3, 4, 5):
                cell.number_format = "0.0%"
            if c_i == 6:
                cell.fill = OK_FILL if flag == "Healthy" else ALERT_FILL
    auto_fit(ws_f, 14, 34)

    # Tab 2: Daily_MIS_Flash
    ws_d = wb.create_sheet("Daily_MIS_Flash")
    ws_d.freeze_panes = "A2"
    d_hdr = ["Order Date", "Orders", "Returned", "Gross Revenue ($)", "Net Revenue ($)", "Return Rate", "Net Profit ($)", "Avg Delivery Days"]
    for c, h in enumerate(d_hdr, 1):
        ws_d.cell(row=1, column=c, value=h)
    style_hdr(ws_d, 1, len(d_hdr))
    for i, row in daily.iterrows():
        r = i + 2
        vals = [row["order_date"], int(row["orders"]), int(row["returned"]), round(row["gross_revenue"], 2), round(row["net_revenue"], 2), f"=C{r}/B{r}", round(row["net_profit"], 2), round(row["avg_delivery_days"], 1)]
        fmts = [None, "#,##0", "#,##0", "$#,##0.00", "$#,##0.00", "0.0%", "$#,##0.00", "0.0"]
        for c, (val, fmt) in enumerate(zip(vals, fmts), 1):
            cell = ws_d.cell(row=r, column=c, value=val)
            cell.border = BORDER
            cell.font = FONT_BODY
            if fmt:
                cell.number_format = fmt
    auto_fit(ws_d)

    # Tab 3: Weekly_MIS_WoW
    ws_w = wb.create_sheet("Weekly_MIS_WoW")
    ws_w.freeze_panes = "A2"
    w_hdr = ["ISO Week", "Orders", "Returned", "Return Rate", "Net Revenue ($)", "Net Margin %", "Net Profit ($)", "WoW Revenue Growth %", "Avg Delivery Days"]
    for c, h in enumerate(w_hdr, 1):
        ws_w.cell(row=1, column=c, value=h)
    style_hdr(ws_w, 1, len(w_hdr))
    for i, row in weekly.iterrows():
        r = i + 2
        wow_f = f"=(E{r}-E{r-1})/E{r-1}" if i > 0 else None
        vals = [row["iso_week"], int(row["orders"]), int(row["returned"]), f"=C{r}/B{r}", round(row["net_revenue"], 2), f"=G{r}/E{r}", round(row["net_profit"], 2), wow_f, round(row["avg_delivery_days"], 1)]
        fmts = [None, "#,##0", "#,##0", "0.0%", "$#,##0.00", "0.0%", "$#,##0.00", "0.0%", "0.0"]
        for c, (val, fmt) in enumerate(zip(vals, fmts), 1):
            cell = ws_w.cell(row=r, column=c, value=val)
            cell.border = BORDER
            cell.font = FONT_BODY
            if fmt:
                cell.number_format = fmt
    auto_fit(ws_w)

    # Tab 4: Dept_Finance_and_Ops_MIS
    ws_o = wb.create_sheet("Dept_Finance_and_Ops_MIS")
    ws_o.freeze_panes = "A2"
    o_hdr = ["Region", "Sales Channel", "Orders", "Delayed (>=8d)", "Delayed %", "Return Rate", "Net Revenue ($)", "Shipping + Fee ($)", "Net Profit ($)", "Net Margin %"]
    for c, h in enumerate(o_hdr, 1):
        ws_o.cell(row=1, column=c, value=h)
    style_hdr(ws_o, 1, len(o_hdr))
    for i, row in dept_ops.iterrows():
        r = i + 2
        vals = [row["region"], row["sales_channel"], int(row["orders"]), int(row["delayed_orders"]), f"=D{r}/C{r}", round(row["returned"] / row["orders"], 4), round(row["net_revenue"], 2), round(row["shipping_cost"] + row["channel_fee"], 2), round(row["net_profit"], 2), f"=I{r}/G{r}"]
        fmts = [None, None, "#,##0", "#,##0", "0.0%", "0.0%", "$#,##0.00", "$#,##0.00", "$#,##0.00", "0.0%"]
        for c, (val, fmt) in enumerate(zip(vals, fmts), 1):
            cell = ws_o.cell(row=r, column=c, value=val)
            cell.border = BORDER
            cell.font = FONT_BODY
            if fmt:
                cell.number_format = fmt
    auto_fit(ws_o)

    # Tab 5: Dept_Marketing_CRM_MIS
    ws_m = wb.create_sheet("Dept_Marketing_CRM_MIS")
    m_hdr = ["Acquisition Channel", "Customers", "Total CAC ($)", "Avg CAC ($)", "Total Orders", "Net Revenue ($)", "Net Profit ($)", "Profit ROI (Profit/CAC)"]
    for c, h in enumerate(m_hdr, 1):
        ws_m.cell(row=1, column=c, value=h)
    style_hdr(ws_m, 1, len(m_hdr))
    for i, row in dept_mkt.iterrows():
        r = i + 2
        vals = [row["acquisition_channel"], int(row["acquired_customers"]), round(row["total_cac"], 2), f"=C{r}/B{r}", int(row["total_orders"]), round(row["total_net_revenue"], 2), round(row["total_net_profit"], 2), f"=G{r}/C{r}"]
        fmts = [None, "#,##0", "$#,##0.00", "$#,##0.00", "#,##0", "$#,##0.00", "$#,##0.00", "0.0\"x\""]
        for c, (val, fmt) in enumerate(zip(vals, fmts), 1):
            cell = ws_m.cell(row=r, column=c, value=val)
            cell.border = BORDER
            cell.font = FONT_BODY
            if fmt:
                cell.number_format = fmt
    auto_fit(ws_m)

    xl_out = EXCEL_DIR / "Automated_MIS_Departmental_Pack.xlsx"
    wb.save(xl_out)

    # Automated Markdown Briefing
    alerts = dept_ops.assign(
        ret_rate=dept_ops["returned"] / dept_ops["orders"],
        net_mgn=dept_ops["net_profit"] / dept_ops["net_revenue"],
    )
    breaches = alerts.loc[(alerts["ret_rate"] > 0.08) | (alerts["net_mgn"] < 0.20)]

    md = f"""# Automated Daily & Weekly MIS Executive Briefing — NovaCart Retail

**Report Date:** {latest_date.strftime('%Y-%m-%d')} | **Active Month:** {latest_month} | **Generated By:** `src/04_automated_mis_reporting.py`

## 1. Automated Cadence Summary
- **MTD Net Revenue ({latest_month}):** \${mtd_rev:,.2f} vs. Target \${mtd_target:,.2f} (**{(mtd_rev/mtd_target*100):.1f}%** attainment)
- **Last 7-Day Net Revenue:** \${last_7_rev:,.2f} (**{wow_7d_pct:+.1f}%** vs. prior 7 days \${prev_7_rev:,.2f})
- **30-Day Daily Orders Tracked:** {int(daily['orders'].sum()):,} orders | Avg Return Rate: **{(daily['returned'].sum()/daily['orders'].sum()*100):.2f}%**

## 2. Automated Exception Alerts (`Return Rate > 8%` or `Net Margin < 20%`)
| Region | Sales Channel | Return Rate | Net Margin % | Delayed >=8d % |
|---|---|---:|---:|---:|
"""
    for _, b in breaches.iterrows():
        md += f"| {b['region']} | {b['sales_channel']} | {b['ret_rate']*100:.1f}% | {b['net_mgn']*100:.1f}% | {b['delayed_orders']/b['orders']*100:.1f}% |\n"

    md += f"""
## 3. Marketing Acquisition ROI Summary
- **Top Revenue Channel:** {dept_mkt.iloc[0]['acquisition_channel']} (\${dept_mkt.iloc[0]['total_net_revenue']:,.2f} net revenue; {int(dept_mkt.iloc[0]['acquired_customers']):,} customers)
- **Full MIS Workbook:** `excel/Automated_MIS_Departmental_Pack.xlsx`
"""
    (REPORTS_DIR / "Automated_MIS_Briefing.md").write_text(md, encoding="utf-8")
    print(f"Generated Project 1 MIS Pack: {xl_out}")


if __name__ == "__main__":
    main()
