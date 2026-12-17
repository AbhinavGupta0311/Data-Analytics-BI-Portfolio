"""
Build Executive Excel Workbook (.xlsx with live formulas, conditional formatting,
and native Excel charts) and Self-Contained Interactive Power BI-Style HTML Dashboard
for Project 1: NovaCart Omnichannel Retail & Customer Revenue Intelligence.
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
DB_PATH = BASE_DIR / "data" / "retail_analytics.db"
CLEAN_DIR = BASE_DIR / "data" / "cleaned"
EXCEL_DIR = BASE_DIR / "excel"
DASH_DIR = BASE_DIR / "dashboard"

EXCEL_DIR.mkdir(parents=True, exist_ok=True)
DASH_DIR.mkdir(parents=True, exist_ok=True)

NAVY_FILL = PatternFill("solid", fgColor="0F172A")
SUBHEADER_FILL = PatternFill("solid", fgColor="1E293B")
CARD_FILL = PatternFill("solid", fgColor="F1F5F9")
ZEBRA_FILL = PatternFill("solid", fgColor="F8FAFC")
GOOD_FILL = PatternFill("solid", fgColor="DCFCE7")
BAD_FILL = PatternFill("solid", fgColor="FEE2E2")

FONT_TITLE = Font(name="Calibri", size=15, bold=True, color="FFFFFF")
FONT_SUBTITLE = Font(name="Calibri", size=10, italic=True, color="CBD5E1")
FONT_HEADER = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
FONT_BOLD = Font(name="Calibri", size=10, bold=True, color="0F172A")
FONT_BODY = Font(name="Calibri", size=10, color="1E293B")
FONT_KPI_VAL = Font(name="Calibri", size=14, bold=True, color="0F172A")
FONT_KPI_LBL = Font(name="Calibri", size=9, bold=True, color="475569")

THIN_BORDER = Border(
    left=Side(style="thin", color="CBD5E1"),
    right=Side(style="thin", color="CBD5E1"),
    top=Side(style="thin", color="CBD5E1"),
    bottom=Side(style="thin", color="CBD5E1"),
)


def style_table_header(ws, row_idx: int, num_cols: int) -> None:
    ws.row_dimensions[row_idx].height = 24
    for col in range(1, num_cols + 1):
        cell = ws.cell(row=row_idx, column=col)
        cell.fill = SUBHEADER_FILL
        cell.font = FONT_HEADER
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER


def auto_fit_columns(ws, min_width: int = 12, max_width: int = 34) -> None:
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        max_len = 0
        for cell in col:
            val = str(cell.value or "")
            if val.startswith("="):
                val = "$123,456.78"
            max_len = max(max_len, len(val))
        ws.column_dimensions[col_letter].width = max(min_width, min(max_width, max_len + 4))


def build_excel_workbook(
    enriched: pd.DataFrame,
    monthly_kpi: pd.DataFrame,
    rfm_summary: pd.DataFrame,
    cohort: pd.DataFrame,
) -> Path:
    wb = Workbook()
    # Remove default sheet
    wb.remove(wb.active)

    # ------------------------------------------------------------------
    # Tab 1: Executive_KPI_Summary (Formula-driven from Monthly_Targets_vs_Actuals)
    # ------------------------------------------------------------------
    ws_exec = wb.create_sheet("Executive_KPI_Summary")
    ws_exec.views.sheetView[0].showGridLines = True

    ws_exec.merge_cells("A1:H1")
    ws_exec["A1"] = "NovaCart Retail — Executive Revenue & Margin KPI Summary (2025–2026)"
    ws_exec["A1"].fill = NAVY_FILL
    ws_exec["A1"].font = FONT_TITLE
    ws_exec["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws_exec.row_dimensions[1].height = 30

    ws_exec.merge_cells("A2:H2")
    ws_exec["A2"] = "Dynamic Excel Model: All KPI cards and regional tables recalculate via SUM, SUMIFS, AVERAGEIFS, and IF formulas."
    ws_exec["A2"].fill = NAVY_FILL
    ws_exec["A2"].font = FONT_SUBTITLE
    ws_exec["A2"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws_exec.row_dimensions[2].height = 20

    last_m_row = len(monthly_kpi) + 1  # Row count in Monthly_Targets_vs_Actuals

    # KPI Cards Row 4-5
    kpis = [
        ("A", "Total Net Revenue", f"=SUM(Monthly_Targets_vs_Actuals!G2:G{last_m_row})", "$#,##0"),
        ("B", "Revenue Target", f"=SUM(Monthly_Targets_vs_Actuals!L2:L{last_m_row})", "$#,##0"),
        ("C", "Target Attainment", "=A5/B5", "0.0%"),
        ("D", "Total Gross Profit", f"=SUM(Monthly_Targets_vs_Actuals!H2:H{last_m_row})", "$#,##0"),
        ("E", "Total Net Profit", f"=SUM(Monthly_Targets_vs_Actuals!I2:I{last_m_row})", "$#,##0"),
        ("F", "Blended Gross Margin", "=D5/A5", "0.0%"),
        ("G", "Total Orders", f"=SUM(Monthly_Targets_vs_Actuals!C2:C{last_m_row})", "#,##0"),
        ("H", "Avg Return Rate", f"=AVERAGE(Monthly_Targets_vs_Actuals!F2:F{last_m_row})", "0.0%"),
    ]
    ws_exec.row_dimensions[4].height = 20
    ws_exec.row_dimensions[5].height = 28
    for col_let, label, formula, num_fmt in kpis:
        lbl_cell = ws_exec[f"{col_let}4"]
        val_cell = ws_exec[f"{col_let}5"]
        lbl_cell.value = label
        lbl_cell.font = FONT_KPI_LBL
        lbl_cell.fill = CARD_FILL
        lbl_cell.alignment = Alignment(horizontal="center", vertical="center")
        lbl_cell.border = THIN_BORDER

        val_cell.value = formula
        val_cell.font = FONT_KPI_VAL
        val_cell.fill = CARD_FILL
        val_cell.number_format = num_fmt
        val_cell.alignment = Alignment(horizontal="center", vertical="center")
        val_cell.border = THIN_BORDER

    # Regional Performance Matrix (Formula-driven via SUMIFS/AVERAGEIFS)
    ws_exec["A7"] = "Regional Target Attainment & Profitability Matrix (Live Formulas)"
    ws_exec["A7"].font = FONT_BOLD

    reg_headers = [
        "Region",
        "Total Orders",
        "Net Revenue ($)",
        "Revenue Target ($)",
        "Target Variance ($)",
        "Attainment %",
        "Net Profit ($)",
        "Avg Return Rate",
    ]
    for idx, h in enumerate(reg_headers, start=1):
        ws_exec.cell(row=8, column=idx, value=h)
    style_table_header(ws_exec, 8, len(reg_headers))

    regions = ["North America", "Europe", "Asia-Pacific", "Latin America"]
    for i, reg in enumerate(regions, start=9):
        ws_exec.cell(row=i, column=1, value=reg).font = FONT_BOLD
        ws_exec.cell(row=i, column=2, value=f'=SUMIFS(Monthly_Targets_vs_Actuals!$C$2:$C${last_m_row},Monthly_Targets_vs_Actuals!$B$2:$B${last_m_row},A{i})').number_format = "#,##0"
        ws_exec.cell(row=i, column=3, value=f'=SUMIFS(Monthly_Targets_vs_Actuals!$G$2:$G${last_m_row},Monthly_Targets_vs_Actuals!$B$2:$B${last_m_row},A{i})').number_format = "$#,##0"
        ws_exec.cell(row=i, column=4, value=f'=SUMIFS(Monthly_Targets_vs_Actuals!$L$2:$L${last_m_row},Monthly_Targets_vs_Actuals!$B$2:$B${last_m_row},A{i})').number_format = "$#,##0"
        ws_exec.cell(row=i, column=5, value=f"=C{i}-D{i}").number_format = "$#,##0;($#,##0);\"-\""
        ws_exec.cell(row=i, column=6, value=f"=C{i}/D{i}").number_format = "0.0%"
        ws_exec.cell(row=i, column=7, value=f'=SUMIFS(Monthly_Targets_vs_Actuals!$I$2:$I${last_m_row},Monthly_Targets_vs_Actuals!$B$2:$B${last_m_row},A{i})').number_format = "$#,##0"
        ws_exec.cell(row=i, column=8, value=f'=AVERAGEIFS(Monthly_Targets_vs_Actuals!$F$2:$F${last_m_row},Monthly_Targets_vs_Actuals!$B$2:$B${last_m_row},A{i})').number_format = "0.0%"
        for c in range(1, 9):
            cell = ws_exec.cell(row=i, column=c)
            cell.border = THIN_BORDER
            if c > 1:
                cell.font = FONT_BODY

    # Total Row 13
    ws_exec.cell(row=13, column=1, value="Total / Blended").font = FONT_BOLD
    for c, fmt in [(2, "#,##0"), (3, "$#,##0"), (4, "$#,##0"), (5, "$#,##0"), (6, "0.0%"), (7, "$#,##0"), (8, "0.0%")]:
        col_l = get_column_letter(c)
        cell = ws_exec.cell(row=13, column=c)
        if c == 6:
            cell.value = "=C13/D13"
        elif c == 8:
            cell.value = "=AVERAGE(H9:H12)"
        else:
            cell.value = f"=SUM({col_l}9:{col_l}12)"
        cell.font = FONT_BOLD
        cell.number_format = fmt
    for c in range(1, 9):
        ws_exec.cell(row=13, column=c).fill = CARD_FILL
        ws_exec.cell(row=13, column=c).border = THIN_BORDER

    # Native Excel Bar Chart: Actual vs Target Revenue by Region
    chart_reg = BarChart()
    chart_reg.type = "col"
    chart_reg.style = 10
    chart_reg.title = "Regional Net Revenue vs. Target ($)"
    chart_reg.y_axis.title = "USD ($)"
    data_ref = Reference(ws_exec, min_col=3, max_col=4, min_row=8, max_row=12)
    cats_ref = Reference(ws_exec, min_col=1, min_row=9, max_row=12)
    chart_reg.add_data(data_ref, titles_from_data=True)
    chart_reg.set_categories(cats_ref)
    chart_reg.width = 16
    chart_reg.height = 9
    ws_exec.add_chart(chart_reg, "A15")

    auto_fit_columns(ws_exec, min_width=14, max_width=24)

    # ------------------------------------------------------------------
    # Tab 2: Monthly_Targets_vs_Actuals (Granular Tracking Table)
    # ------------------------------------------------------------------
    ws_m = wb.create_sheet("Monthly_Targets_vs_Actuals")
    ws_m.freeze_panes = "A2"
    m_headers = [
        "Order Month",
        "Region",
        "Total Orders",
        "Completed Orders",
        "Returned Orders",
        "Return Rate",
        "Net Revenue ($)",
        "Gross Profit ($)",
        "Net Profit ($)",
        "Gross Margin %",
        "AOV ($)",
        "Revenue Target ($)",
        "Variance ($)",
        "Target Status",
    ]
    for c, h in enumerate(m_headers, 1):
        ws_m.cell(row=1, column=c, value=h)
    style_table_header(ws_m, 1, len(m_headers))

    m_sorted = monthly_kpi.sort_values(["order_month", "region"]).reset_index(drop=True)
    for r_idx, row in m_sorted.iterrows():
        r = r_idx + 2
        vals = [
            row["order_month"],
            row["region"],
            int(row["total_orders"]),
            int(row["completed_orders"]),
            int(row["returned_orders"]),
            f"=E{r}/C{r}",
            float(row["net_revenue"]),
            float(row["gross_profit"]),
            float(row["net_profit"]),
            f"=H{r}/G{r}",
            f"=G{r}/D{r}",
            float(row["revenue_target"]),
            f"=G{r}-L{r}",
            f'=IF(G{r}>=L{r},"On Target","Below Target")',
        ]
        fmts = [None, None, "#,##0", "#,##0", "#,##0", "0.0%", "$#,##0.00", "$#,##0.00", "$#,##0.00", "0.0%", "$#,##0.00", "$#,##0.00", "$#,##0.00;($#,##0.00);\"-\"", None]
        for c, (val, fmt) in enumerate(zip(vals, fmts), 1):
            cell = ws_m.cell(row=r, column=c, value=val)
            cell.font = FONT_BODY
            cell.border = THIN_BORDER
            if fmt:
                cell.number_format = fmt
            if r % 2 == 1:
                cell.fill = ZEBRA_FILL

    ws_m.conditional_formatting.add(
        f"J2:J{len(m_sorted)+1}",
        ColorScaleRule(start_type="min", start_color="FEE2E2", mid_type="percentile", mid_value=50, mid_color="FEF9C3", end_type="max", end_color="DCFCE7"),
    )
    auto_fit_columns(ws_m)

    # ------------------------------------------------------------------
    # Tab 3: Channel_Category_Matrix
    # ------------------------------------------------------------------
    ws_cc = wb.create_sheet("Channel_Category_Matrix")
    ws_cc.freeze_panes = "A2"
    cc_df = (
        enriched.groupby(["sales_channel", "category"], as_index=False)
        .agg(
            orders=("order_id", "count"),
            returned=("is_returned", "sum"),
            net_revenue=("net_revenue", "sum"),
            gross_profit=("gross_profit", "sum"),
            channel_fee=("channel_fee", "sum"),
            shipping_cost=("shipping_cost", "sum"),
            net_profit=("net_profit", "sum"),
            avg_discount=("discount_pct", "mean"),
        )
        .sort_values(["sales_channel", "net_profit"], ascending=[True, False])
        .reset_index(drop=True)
    )
    cc_headers = [
        "Sales Channel",
        "Category",
        "Orders",
        "Returned",
        "Return Rate",
        "Net Revenue ($)",
        "Gross Profit ($)",
        "Channel & Shipping ($)",
        "Net Profit ($)",
        "Net Margin %",
        "Avg Discount %",
    ]
    for c, h in enumerate(cc_headers, 1):
        ws_cc.cell(row=1, column=c, value=h)
    style_table_header(ws_cc, 1, len(cc_headers))

    for idx, row in cc_df.iterrows():
        r = idx + 2
        vals = [
            row["sales_channel"],
            row["category"],
            int(row["orders"]),
            int(row["returned"]),
            f"=D{r}/C{r}",
            round(float(row["net_revenue"]), 2),
            round(float(row["gross_profit"]), 2),
            round(float(row["channel_fee"] + row["shipping_cost"]), 2),
            round(float(row["net_profit"]), 2),
            f"=I{r}/F{r}",
            round(float(row["avg_discount"]), 4),
        ]
        fmts = [None, None, "#,##0", "#,##0", "0.0%", "$#,##0.00", "$#,##0.00", "$#,##0.00", "$#,##0.00", "0.0%", "0.0%"]
        for c, (val, fmt) in enumerate(zip(vals, fmts), 1):
            cell = ws_cc.cell(row=r, column=c, value=val)
            cell.font = FONT_BODY
            cell.border = THIN_BORDER
            if fmt:
                cell.number_format = fmt
    ws_cc.conditional_formatting.add(
        f"J2:J{len(cc_df)+1}",
        ColorScaleRule(start_type="min", start_color="FEE2E2", mid_type="percentile", mid_value=50, mid_color="FEF9C3", end_type="max", end_color="DCFCE7"),
    )
    auto_fit_columns(ws_cc)

    # ------------------------------------------------------------------
    # Tab 4: RFM_Customer_Segments
    # ------------------------------------------------------------------
    ws_rfm = wb.create_sheet("RFM_Customer_Segments")
    rfm_headers = [
        "RFM Segment",
        "Customers",
        "Customer Share %",
        "Avg Recency (Days)",
        "Avg Orders",
        "Avg LTV ($)",
        "Total Revenue ($)",
        "Revenue Share %",
        "Total Net Profit ($)",
    ]
    for c, h in enumerate(rfm_headers, 1):
        ws_rfm.cell(row=1, column=c, value=h)
    style_table_header(ws_rfm, 1, len(rfm_headers))

    last_rfm_row = len(rfm_summary) + 1
    for idx, row in rfm_summary.reset_index(drop=True).iterrows():
        r = idx + 2
        vals = [
            row["rfm_segment"],
            int(row["customers"]),
            f"=B{r}/SUM($B$2:$B${last_rfm_row})",
            round(float(row["avg_recency_days"]), 1),
            round(float(row["avg_frequency"]), 2),
            round(float(row["avg_monetary"]), 2),
            round(float(row["total_revenue"]), 2),
            f"=G{r}/SUM($G$2:$G${last_rfm_row})",
            round(float(row["total_net_profit"]), 2),
        ]
        fmts = [None, "#,##0", "0.0%", "0.0", "0.00", "$#,##0.00", "$#,##0.00", "0.0%", "$#,##0.00"]
        for c, (val, fmt) in enumerate(zip(vals, fmts), 1):
            cell = ws_rfm.cell(row=r, column=c, value=val)
            cell.font = FONT_BODY
            cell.border = THIN_BORDER
            if fmt:
                cell.number_format = fmt

    chart_rfm = BarChart()
    chart_rfm.type = "bar"
    chart_rfm.style = 11
    chart_rfm.title = "Revenue Contribution by RFM Segment ($)"
    chart_rfm.add_data(Reference(ws_rfm, min_col=7, max_col=7, min_row=1, max_row=last_rfm_row), titles_from_data=True)
    chart_rfm.set_categories(Reference(ws_rfm, min_col=1, min_row=2, max_row=last_rfm_row))
    chart_rfm.width = 16
    chart_rfm.height = 8
    ws_rfm.add_chart(chart_rfm, "A9")
    auto_fit_columns(ws_rfm)

    # ------------------------------------------------------------------
    # Tab 5: Cohort_Retention_Matrix
    # ------------------------------------------------------------------
    ws_coh = wb.create_sheet("Cohort_Retention_Matrix")
    ws_coh.cell(row=1, column=1, value="Cohort Month")
    for c_idx, col_num in enumerate(cohort.columns, start=2):
        ws_coh.cell(row=1, column=c_idx, value=f"M+{col_num}")
    style_table_header(ws_coh, 1, len(cohort.columns) + 1)

    for r_idx, (coh_m, row_vals) in enumerate(cohort.iterrows(), start=2):
        ws_coh.cell(row=r_idx, column=1, value=coh_m).font = FONT_BOLD
        ws_coh.cell(row=r_idx, column=1).border = THIN_BORDER
        for c_idx, val in enumerate(row_vals, start=2):
            cell = ws_coh.cell(row=r_idx, column=c_idx, value=float(val) if val > 0 else None)
            cell.number_format = "0.0%"
            cell.font = FONT_BODY
            cell.border = THIN_BORDER
    auto_fit_columns(ws_coh, min_width=10, max_width=16)

    # ------------------------------------------------------------------
    # Tab 6: Data_Dictionary
    # ------------------------------------------------------------------
    ws_dd = wb.create_sheet("Data_Dictionary")
    dd_rows = [
        ("Field / KPI", "Definition", "Formula / Source"),
        ("net_revenue", "Recognized revenue after discounts; $0 for returned orders", "SUM(gross_revenue - discount_amount) where is_returned = 0"),
        ("gross_profit", "Net revenue minus cost of goods sold (COGS)", "net_revenue - (quantity * unit_cost)"),
        ("net_profit", "Bottom-line order profit after shipping and 10% Marketplace fee", "gross_profit - shipping_cost - channel_fee"),
        ("gross_margin_pct", "Share of net revenue retained after COGS", "gross_profit / net_revenue"),
        ("return_rate", "Percentage of total orders returned by customers", "returned_orders / total_orders"),
        ("AOV", "Average Order Value across completed orders", "net_revenue / completed_orders"),
        ("RFM Segment", "Recency, Frequency, Monetary quartile-based customer tier", "SQL NTILE(4) & Pandas qcut"),
        ("Cohort Retention %", "Percentage of cohort making a repeat purchase in month M+k", "Unique repeat buyers / Cohort M+0 buyers"),
    ]
    for r_idx, row_vals in enumerate(dd_rows, start=1):
        for c_idx, val in enumerate(row_vals, start=1):
            cell = ws_dd.cell(row=r_idx, column=c_idx, value=val)
            cell.border = THIN_BORDER
            cell.font = FONT_BODY
    style_table_header(ws_dd, 1, 3)
    auto_fit_columns(ws_dd, min_width=18, max_width=55)

    out_path = EXCEL_DIR / "Retail_KPI_Executive_Workbook.xlsx"
    wb.save(out_path)
    return out_path


def build_interactive_dashboard(
    enriched: pd.DataFrame,
    monthly_kpi: pd.DataFrame,
    rfm_summary: pd.DataFrame,
    cohort: pd.DataFrame,
) -> Path:
    # Prepare compact aggregated payload so the HTML dashboard filters instantaneously across all slicers
    agg_records = (
        enriched.groupby(["order_year", "order_month", "region", "sales_channel", "category"], as_index=False)
        .agg(
            orders=("order_id", "count"),
            completed=("is_returned", lambda s: int((s == 0).sum())),
            returned=("is_returned", "sum"),
            net_revenue=("net_revenue", "sum"),
            gross_profit=("gross_profit", "sum"),
            net_profit=("net_profit", "sum"),
            discount_sum=("discount_amount", "sum"),
            gross_rev_sum=("gross_revenue", "sum"),
        )
    )
    # Attach monthly regional targets scaled cleanly for region/month display
    targets_df = monthly_kpi[["order_month", "region", "revenue_target"]].drop_duplicates()

    subcat_records = (
        enriched.groupby(["order_year", "region", "sales_channel", "category", "sub_category"], as_index=False)
        .agg(
            orders=("order_id", "count"),
            returned=("is_returned", "sum"),
            net_revenue=("net_revenue", "sum"),
            net_profit=("net_profit", "sum"),
        )
    )

    payload = {
        "facts": agg_records.round(2).to_dict(orient="records"),
        "targets": targets_df.round(2).to_dict(orient="records"),
        "subcats": subcat_records.round(2).to_dict(orient="records"),
        "rfm": rfm_summary.round(4).to_dict(orient="records"),
        "cohort": {
            "months": list(cohort.index),
            "cols": [f"M+{c}" for c in cohort.columns],
            "values": (cohort.values * 100).round(1).tolist(),
        },
    }

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>NovaCart Retail — Executive Revenue & BI Dashboard</title>
  <style>
    :root {{
      --bg: #0b1120;
      --panel: #111827;
      --panel-2: #1e293b;
      --border: #334155;
      --text: #f8fafc;
      --muted: #94a3b8;
      --blue: #3b82f6;
      --teal: #14b8a6;
      --amber: #f59e0b;
      --rose: #f43f5e;
      --green: #22c55e;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
      background: var(--bg);
      color: var(--text);
      padding: 20px 24px 40px;
      line-height: 1.45;
    }}
    .topbar {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 16px;
      padding-bottom: 18px;
      border-bottom: 1px solid var(--border);
      margin-bottom: 18px;
    }}
    .brand h1 {{ font-size: 1.4rem; font-weight: 700; letter-spacing: -0.02em; }}
    .brand p {{ font-size: 0.85rem; color: var(--muted); margin-top: 2px; }}
    .slicers {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
    }}
    .slicer-group {{ display: flex; flex-direction: column; gap: 4px; }}
    .slicer-group label {{ font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); }}
    select, button {{
      background: var(--panel-2);
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 7px 12px;
      font-size: 0.84rem;
      cursor: pointer;
    }}
    button.reset-btn {{ background: #2563eb; border-color: #2563eb; font-weight: 600; margin-top: 15px; }}
    button.reset-btn:hover {{ background: #1d4ed8; }}
    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(185px, 1fr));
      gap: 14px;
      margin-bottom: 18px;
    }}
    .kpi-card {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 14px 16px;
      position: relative;
      overflow: hidden;
    }}
    .kpi-card::before {{
      content: "";
      position: absolute;
      top: 0; left: 0; right: 0;
      height: 3px;
      background: var(--blue);
    }}
    .kpi-card.teal::before {{ background: var(--teal); }}
    .kpi-card.amber::before {{ background: var(--amber); }}
    .kpi-card.rose::before {{ background: var(--rose); }}
    .kpi-label {{ font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.05em; color: var(--muted); }}
    .kpi-val {{ font-size: 1.55rem; font-weight: 700; margin: 6px 0 4px; }}
    .kpi-sub {{ font-size: 0.78rem; color: var(--muted); }}
    .badge {{ display: inline-block; padding: 2px 7px; border-radius: 999px; font-size: 0.72rem; font-weight: 600; }}
    .badge.good {{ background: rgba(34,197,94,0.16); color: #4ade80; }}
    .badge.warn {{ background: rgba(244,63,94,0.16); color: #fb7185; }}
    .charts-grid {{
      display: grid;
      grid-template-columns: 1.45fr 1fr;
      gap: 16px;
      margin-bottom: 16px;
    }}
    @media (max-width: 1050px) {{
      .charts-grid {{ grid-template-columns: 1fr; }}
    }}
    .panel {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 16px 18px;
    }}
    .panel-header {{
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      margin-bottom: 12px;
    }}
    .panel-title {{ font-size: 0.98rem; font-weight: 600; }}
    .panel-sub {{ font-size: 0.78rem; color: var(--muted); }}
    svg {{ width: 100%; height: auto; display: block; }}
    .bar-row {{ margin-bottom: 11px; }}
    .bar-meta {{ display: flex; justify-content: space-between; font-size: 0.82rem; margin-bottom: 4px; }}
    .bar-track {{ background: var(--panel-2); border-radius: 6px; height: 11px; overflow: hidden; }}
    .bar-fill {{ height: 100%; border-radius: 6px; transition: width 0.3s ease; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.82rem; }}
    th, td {{ padding: 8px 10px; border-bottom: 1px solid var(--border); text-align: left; }}
    th {{ color: var(--muted); font-weight: 600; font-size: 0.74rem; text-transform: uppercase; }}
    td.num, th.num {{ text-align: right; }}
    .heatmap-grid {{ overflow-x: auto; }}
    .hm-cell {{ text-align: center; font-size: 0.74rem; font-weight: 600; border-radius: 4px; padding: 5px 4px; }}
  </style>
</head>
<body>
  <div class="topbar">
    <div class="brand">
      <h1>NovaCart Omnichannel Retail — Executive Revenue & BI Dashboard</h1>
      <p>Interactive Power BI-Style Analytics | Cleaned SQL Star Schema (12,378 Orders | Jan 2025 – Nov 2026)</p>
    </div>
    <div class="slicers">
      <div class="slicer-group">
        <label>Year</label>
        <select id="fYear">
          <option value="ALL">All Years</option>
          <option value="2025">2025</option>
          <option value="2026">2026 (YTD)</option>
        </select>
      </div>
      <div class="slicer-group">
        <label>Region</label>
        <select id="fRegion">
          <option value="ALL">All Regions</option>
        </select>
      </div>
      <div class="slicer-group">
        <label>Sales Channel</label>
        <select id="fChannel">
          <option value="ALL">All Channels</option>
        </select>
      </div>
      <div class="slicer-group">
        <label>Category</label>
        <select id="fCategory">
          <option value="ALL">All Categories</option>
        </select>
      </div>
      <button class="reset-btn" onclick="resetFilters()">Reset Filters</button>
    </div>
  </div>

  <div class="kpi-grid" id="kpiGrid"></div>

  <div class="charts-grid">
    <div class="panel">
      <div class="panel-header">
        <div class="panel-title">Monthly Net Revenue vs. Target & Net Profit</div>
        <div class="panel-sub">Blue Bars = Net Revenue | Red Line = Target | Teal = Net Profit</div>
      </div>
      <svg id="trendSvg" viewBox="0 0 760 270"></svg>
    </div>
    <div class="panel">
      <div class="panel-header">
        <div class="panel-title">Channel Revenue & Net Margin %</div>
        <div class="panel-sub">Post-shipping & 10% Marketplace commission</div>
      </div>
      <div id="channelBars"></div>
    </div>
  </div>

  <div class="charts-grid">
    <div class="panel">
      <div class="panel-header">
        <div class="panel-title">Category Profitability & Return Rate Diagnostics</div>
        <div class="panel-sub">Sorted by Net Profit contribution</div>
      </div>
      <div id="categoryBars"></div>
    </div>
    <div class="panel">
      <div class="panel-header">
        <div class="panel-title">Customer RFM Segment Value (2025–2026)</div>
        <div class="panel-sub">Full-period customer lifetime segments</div>
      </div>
      <div id="rfmTableWrap"></div>
    </div>
  </div>

  <div class="charts-grid">
    <div class="panel">
      <div class="panel-header">
        <div class="panel-title">Sub-Category Drill-Down (Filtered)</div>
        <div class="panel-sub">Identify margin leaks & return hotspots</div>
      </div>
      <div style="max-height: 310px; overflow-y: auto;">
        <table id="subcatTable">
          <thead>
            <tr>
              <th>Category</th><th>Sub-Category</th><th class="num">Orders</th>
              <th class="num">Return %</th><th class="num">Net Revenue</th>
              <th class="num">Net Profit</th><th class="num">Net Margin</th>
            </tr>
          </thead>
          <tbody></tbody>
        </table>
      </div>
    </div>
    <div class="panel">
      <div class="panel-header">
        <div class="panel-title">2025 Cohort Repeat Retention Matrix (%)</div>
        <div class="panel-sub">M+1 to M+11 repeat purchase %</div>
      </div>
      <div class="heatmap-grid" id="cohortWrap"></div>
    </div>
  </div>

<script>
const DATA = {json.dumps(payload)};

const fmtUSD = v => "$" + Math.round(v).toLocaleString("en-US");
const fmtPct = v => v.toFixed(1) + "%";

function initFilters() {{
  const uniq = (arr, k) => [...new Set(arr.map(x => x[k]))].sort();
  const populate = (id, vals) => {{
    const el = document.getElementById(id);
    vals.forEach(v => {{
      const opt = document.createElement("option");
      opt.value = v; opt.textContent = v;
      el.appendChild(opt);
    }});
  }};
  populate("fRegion", uniq(DATA.facts, "region"));
  populate("fChannel", uniq(DATA.facts, "sales_channel"));
  populate("fCategory", uniq(DATA.facts, "category"));
  ["fYear", "fRegion", "fChannel", "fCategory"].forEach(id =>
    document.getElementById(id).addEventListener("change", render)
  );
}}

function resetFilters() {{
  ["fYear", "fRegion", "fChannel", "fCategory"].forEach(id => document.getElementById(id).value = "ALL");
  render();
}}

function render() {{
  const y = document.getElementById("fYear").value;
  const r = document.getElementById("fRegion").value;
  const ch = document.getElementById("fChannel").value;
  const cat = document.getElementById("fCategory").value;

  const filtered = DATA.facts.filter(d =>
    (y === "ALL" || String(d.order_year) === y) &&
    (r === "ALL" || d.region === r) &&
    (ch === "ALL" || d.sales_channel === ch) &&
    (cat === "ALL" || d.category === cat)
  );

  const sum = (arr, k) => arr.reduce((a, b) => a + b[k], 0);
  const netRev = sum(filtered, "net_revenue");
  const grossProf = sum(filtered, "gross_profit");
  const netProf = sum(filtered, "net_profit");
  const orders = sum(filtered, "orders");
  const completed = sum(filtered, "completed");
  const returned = sum(filtered, "returned");

  const filteredTargets = DATA.targets.filter(t =>
    (y === "ALL" || t.order_month.startsWith(y)) &&
    (r === "ALL" || t.region === r)
  );
  const targetRev = sum(filteredTargets, "revenue_target");
  const attainment = targetRev > 0 ? (netRev / targetRev * 100) : 0;
  const grossMargin = netRev > 0 ? (grossProf / netRev * 100) : 0;
  const netMargin = netRev > 0 ? (netProf / netRev * 100) : 0;
  const retRate = orders > 0 ? (returned / orders * 100) : 0;
  const aov = completed > 0 ? (netRev / completed) : 0;

  document.getElementById("kpiGrid").innerHTML = `
    <div class="kpi-card">
      <div class="kpi-label">Net Revenue</div>
      <div class="kpi-val">${{fmtUSD(netRev)}}</div>
      <div class="kpi-sub">${{orders.toLocaleString()}} total orders</div>
    </div>
    <div class="kpi-card teal">
      <div class="kpi-label">Target Attainment</div>
      <div class="kpi-val">${{fmtPct(attainment)}}</div>
      <div class="kpi-sub"><span class="badge ${{attainment >= 95 ? 'good' : 'warn'}}">Target: ${{fmtUSD(targetRev)}}</span></div>
    </div>
    <div class="kpi-card teal">
      <div class="kpi-label">Gross Margin %</div>
      <div class="kpi-val">${{fmtPct(grossMargin)}}</div>
      <div class="kpi-sub">Gross Profit: ${{fmtUSD(grossProf)}}</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Net Profit</div>
      <div class="kpi-val">${{fmtUSD(netProf)}}</div>
      <div class="kpi-sub">Net Margin: ${{fmtPct(netMargin)}}</div>
    </div>
    <div class="kpi-card amber">
      <div class="kpi-label">Avg Order Value</div>
      <div class="kpi-val">${{fmtUSD(aov)}}</div>
      <div class="kpi-sub">${{completed.toLocaleString()}} completed orders</div>
    </div>
    <div class="kpi-card rose">
      <div class="kpi-label">Return Rate</div>
      <div class="kpi-val">${{fmtPct(retRate)}}</div>
      <div class="kpi-sub"><span class="badge ${{retRate <= 8 ? 'good' : 'warn'}}">${{returned.toLocaleString()}} returned</span></div>
    </div>
  `;

  renderTrend(filtered, filteredTargets);
  renderGroupedBars(filtered, "sales_channel", "channelBars", "#3b82f6");
  renderGroupedBars(filtered, "category", "categoryBars", "#14b8a6");
  renderSubcats(y, r, ch, cat);
}}

function renderTrend(filtered, filteredTargets) {{
  const byMonth = {{}};
  filtered.forEach(d => {{
    if (!byMonth[d.order_month]) byMonth[d.order_month] = {{ rev: 0, prof: 0, tgt: 0 }};
    byMonth[d.order_month].rev += d.net_revenue;
    byMonth[d.order_month].prof += d.net_profit;
  }});
  filteredTargets.forEach(t => {{
    if (!byMonth[t.order_month]) byMonth[t.order_month] = {{ rev: 0, prof: 0, tgt: 0 }};
    byMonth[t.order_month].tgt += t.revenue_target;
  }});

  const months = Object.keys(byMonth).sort();
  const svg = document.getElementById("trendSvg");
  if (months.length === 0) {{ svg.innerHTML = ""; return; }}

  const W = 760, H = 270, padL = 55, padR = 20, padT = 20, padB = 46;
  const maxVal = Math.max(...months.map(m => Math.max(byMonth[m].rev, byMonth[m].tgt))) * 1.12 || 1;
  const plotW = W - padL - padR, plotH = H - padT - padB;
  const step = plotW / months.length;
  const barW = Math.max(8, step * 0.56);

  let out = "";
  for (let i = 0; i <= 4; i++) {{
    const y = padT + (plotH * i / 4);
    const val = maxVal * (1 - i / 4);
    out += `<line x1="${{padL}}" y1="${{y}}" x2="${{W-padR}}" y2="${{y}}" stroke="#1e293b" stroke-width="1"/>`;
    out += `<text x="${{padL-8}}" y="${{y+4}}" text-anchor="end" fill="#94a3b8" font-size="10">$${{Math.round(val/1000)}}K</text>`;
  }}

  let tgtPts = [], profPts = [];
  months.forEach((m, i) => {{
    const d = byMonth[m];
    const cx = padL + i * step + step / 2;
    const hRev = (d.rev / maxVal) * plotH;
    const yRev = padT + plotH - hRev;
    out += `<rect x="${{cx - barW/2}}" y="${{yRev}}" width="${{barW}}" height="${{hRev}}" rx="3" fill="#3b82f6" opacity="0.85">
      <title>${{m}} | Rev: ${{fmtUSD(d.rev)}} | Target: ${{fmtUSD(d.tgt)}} | Net Profit: ${{fmtUSD(d.prof)}}</title>
    </rect>`;

    const yTgt = padT + plotH - (d.tgt / maxVal) * plotH;
    const yProf = padT + plotH - (Math.max(0, d.prof) / maxVal) * plotH;
    tgtPts.push(`${{cx}},${{yTgt}}`);
    profPts.push(`${{cx}},${{yProf}}`);

    if (i % 2 === 0 || months.length <= 12) {{
      out += `<text x="${{cx}}" y="${{H-16}}" text-anchor="middle" fill="#94a3b8" font-size="9.5" transform="rotate(-30 ${{cx}},${{H-16}})">${{m.slice(2)}}</text>`;
    }}
  }});

  out += `<polyline fill="none" stroke="#f43f5e" stroke-width="2.2" points="${{tgtPts.join(' ')}}"/>`;
  out += `<polyline fill="none" stroke="#14b8a6" stroke-width="2" stroke-dasharray="4 3" points="${{profPts.join(' ')}}"/>`;
  svg.innerHTML = out;
}}

function renderGroupedBars(filtered, key, targetId, baseColor) {{
  const map = {{}};
  filtered.forEach(d => {{
    if (!map[d[key]]) map[d[key]] = {{ rev: 0, prof: 0, orders: 0, ret: 0 }};
    map[d[key]].rev += d.net_revenue;
    map[d[key]].prof += d.net_profit;
    map[d[key]].orders += d.orders;
    map[d[key]].ret += d.returned;
  }});
  const rows = Object.entries(map).map(([k, v]) => ({{ name: k, ...v }})).sort((a, b) => b.rev - a.rev);
  const maxRev = Math.max(...rows.map(r => r.rev)) || 1;
  document.getElementById(targetId).innerHTML = rows.map(r => {{
    const margin = r.rev > 0 ? (r.prof / r.rev * 100) : 0;
    const ret = r.orders > 0 ? (r.ret / r.orders * 100) : 0;
    const pct = (r.rev / maxRev * 100).toFixed(1);
    return `
      <div class="bar-row">
        <div class="bar-meta">
          <strong>${{r.name}}</strong>
          <span>${{fmtUSD(r.rev)}} | Profit ${{fmtUSD(r.prof)}} (${{margin.toFixed(1)}}%) | Ret ${{ret.toFixed(1)}}%</span>
        </div>
        <div class="bar-track"><div class="bar-fill" style="width:${{pct}}%; background:${{ret > 9 ? '#f43f5e' : baseColor}};"></div></div>
      </div>
    `;
  }}).join("");
}}

function renderSubcats(y, r, ch, cat) {{
  const rows = DATA.subcats.filter(d =>
    (y === "ALL" || String(d.order_year) === y) &&
    (r === "ALL" || d.region === r) &&
    (ch === "ALL" || d.sales_channel === ch) &&
    (cat === "ALL" || d.category === cat)
  );
  const map = {{}};
  rows.forEach(d => {{
    const k = d.category + "||" + d.sub_category;
    if (!map[k]) map[k] = {{ category: d.category, sub: d.sub_category, orders: 0, ret: 0, rev: 0, prof: 0 }};
    map[k].orders += d.orders;
    map[k].ret += d.returned;
    map[k].rev += d.net_revenue;
    map[k].prof += d.net_profit;
  }});
  const sorted = Object.values(map).sort((a, b) => b.prof - a.prof);
  document.querySelector("#subcatTable tbody").innerHTML = sorted.map(s => {{
    const ret = s.orders > 0 ? (s.ret / s.orders * 100) : 0;
    const mgn = s.rev > 0 ? (s.prof / s.rev * 100) : 0;
    return `<tr>
      <td>${{s.category}}</td><td>${{s.sub}}</td>
      <td class="num">${{s.orders.toLocaleString()}}</td>
      <td class="num"><span class="badge ${{ret > 9 ? 'warn' : 'good'}}">${{ret.toFixed(1)}}%</span></td>
      <td class="num">${{fmtUSD(s.rev)}}</td>
      <td class="num">${{fmtUSD(s.prof)}}</td>
      <td class="num">${{mgn.toFixed(1)}}%</td>
    </tr>`;
  }}).join("");
}}

function renderStaticPanels() {{
  document.getElementById("rfmTableWrap").innerHTML = `
    <table>
      <thead><tr><th>Segment</th><th class="num">Customers</th><th class="num">Avg Orders</th><th class="num">Avg LTV</th><th class="num">Total Revenue</th><th class="num">Share</th></tr></thead>
      <tbody>
        ${{DATA.rfm.map(r => `<tr>
          <td><strong>${{r.rfm_segment}}</strong></td>
          <td class="num">${{r.customers.toLocaleString()}}</td>
          <td class="num">${{r.avg_frequency.toFixed(1)}}</td>
          <td class="num">${{fmtUSD(r.avg_monetary)}}</td>
          <td class="num">${{fmtUSD(r.total_revenue)}}</td>
          <td class="num">${{(r.revenue_share_pct * 100).toFixed(1)}}%</td>
        </tr>`).join("")}}
      </tbody>
    </table>
  `;

  const coh = DATA.cohort;
  let chHtml = `<table><thead><tr><th>Cohort</th>${{coh.cols.map(c => `<th class="num">${{c}}</th>`).join("")}}</tr></thead><tbody>`;
  coh.months.forEach((m, i) => {{
    chHtml += `<tr><td><strong>${{m}}</strong></td>`;
    coh.values[i].forEach((v, j) => {{
      if (v <= 0) {{ chHtml += `<td class="num" style="color:#475569">-</td>`; return; }}
      const alpha = Math.min(0.85, Math.max(0.12, v / 55));
      chHtml += `<td><div class="hm-cell" style="background:rgba(20,184,166,${{alpha}}); color:#f8fafc;">${{v.toFixed(0)}}%</div></td>`;
    }});
    chHtml += `</tr>`;
  }});
  chHtml += `</tbody></table>`;
  document.getElementById("cohortWrap").innerHTML = chHtml;
}}

initFilters();
renderStaticPanels();
render();
</script>
</body>
</html>"""

    out_path = DASH_DIR / "index.html"
    out_path.write_text(html, encoding="utf-8")
    return out_path


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    try:
        enriched = pd.read_sql_query("SELECT * FROM vw_order_enriched", conn)
        monthly_kpi = pd.read_sql_query("SELECT * FROM vw_monthly_regional_kpis", conn)
    finally:
        conn.close()

    rfm_summary = pd.read_csv(CLEAN_DIR / "rfm_segment_summary.csv")
    cohort = pd.read_csv(CLEAN_DIR / "cohort_retention_matrix.csv", index_col=0)

    excel_path = build_excel_workbook(enriched, monthly_kpi, rfm_summary, cohort)
    dash_path = build_interactive_dashboard(enriched, monthly_kpi, rfm_summary, cohort)
    print(f"Built Excel workbook: {excel_path}")
    print(f"Built Interactive Dashboard: {dash_path}")


if __name__ == "__main__":
    main()
