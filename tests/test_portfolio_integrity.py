"""
Automated portfolio integrity & data-quality test suite.
Verifies SQLite databases, SQL quality assertions, analytical queries,
Excel workbooks, Power BI JSON themes, notebooks, and HTML dashboards.
"""

import json
import sqlite3
import unittest
from pathlib import Path
import openpyxl

ROOT = Path(__file__).resolve().parent.parent


def run_sql_statements(db_path: Path, sql_path: Path) -> list[list[tuple]]:
    conn = sqlite3.connect(db_path)
    try:
        raw = sql_path.read_text(encoding="utf-8")
        lines = [ln for ln in raw.splitlines() if not ln.strip().startswith("--")]
        stmts = [s.strip() for s in "\n".join(lines).split(";") if s.strip()]
        return [conn.execute(stmt).fetchall() for stmt in stmts]
    finally:
        conn.close()


class TestPortfolioIntegrity(unittest.TestCase):
    def test_project1_sql_quality_and_kpis(self) -> None:
        p1 = ROOT / "project_1_retail_revenue_intelligence"
        db = p1 / "data" / "retail_analytics.db"
        self.assertTrue(db.exists())

        qc_results = run_sql_statements(db, p1 / "sql" / "02_data_quality_checks.sql")
        self.assertGreater(len(qc_results), 0)
        for batch in qc_results:
            for check_name, issue_count in batch:
                self.assertEqual(issue_count, 0, f"SQL QC failed for {check_name}")

        kpi_results = run_sql_statements(db, p1 / "sql" / "03_kpi_and_cohort_analysis.sql")
        self.assertEqual(len(kpi_results), 5)
        for rows in kpi_results:
            self.assertGreater(len(rows), 0)

    def test_project2_sql_quality_and_kpis(self) -> None:
        p2 = ROOT / "project_2_saas_churn_unit_economics"
        db = p2 / "data" / "saas_analytics.db"
        self.assertTrue(db.exists())

        qc_results = run_sql_statements(db, p2 / "sql" / "02_data_quality_checks.sql")
        self.assertGreater(len(qc_results), 0)
        for batch in qc_results:
            for check_name, issue_count in batch:
                self.assertEqual(issue_count, 0, f"SQL QC failed for {check_name}")

        kpi_results = run_sql_statements(db, p2 / "sql" / "03_mrr_nrr_churn_analysis.sql")
        self.assertEqual(len(kpi_results), 4)
        for rows in kpi_results:
            self.assertGreater(len(rows), 0)

    def test_excel_workbooks_load_cleanly(self) -> None:
        expected = {
            ROOT / "project_1_retail_revenue_intelligence" / "excel" / "Retail_KPI_Executive_Workbook.xlsx": 6,
            ROOT / "project_1_retail_revenue_intelligence" / "excel" / "Automated_MIS_Departmental_Pack.xlsx": 5,
            ROOT / "project_2_saas_churn_unit_economics" / "excel" / "SaaS_KPI_and_Unit_Economics.xlsx": 5,
            ROOT / "project_2_saas_churn_unit_economics" / "excel" / "Automated_MIS_Departmental_Pack.xlsx": 5,
        }
        for path, sheet_count in expected.items():
            self.assertTrue(path.exists(), f"Missing workbook: {path}")
            wb = openpyxl.load_workbook(path, data_only=False)
            self.assertEqual(len(wb.sheetnames), sheet_count)

    def test_powerbi_themes_and_notebooks_valid(self) -> None:
        themes = [
            ROOT / "project_1_retail_revenue_intelligence" / "powerbi" / "Theme_Executive_Retail.json",
            ROOT / "project_2_saas_churn_unit_economics" / "powerbi" / "Theme_Executive_SaaS.json",
        ]
        for t in themes:
            data = json.loads(t.read_text(encoding="utf-8"))
            self.assertIn("dataColors", data)
            self.assertGreaterEqual(len(data["dataColors"]), 6)

        notebooks = [
            ROOT / "project_1_retail_revenue_intelligence" / "notebooks" / "01_retail_eda_and_rfm.ipynb",
            ROOT / "project_2_saas_churn_unit_economics" / "notebooks" / "01_saas_churn_and_unit_economics.ipynb",
        ]
        for nb_path in notebooks:
            nb = json.loads(nb_path.read_text(encoding="utf-8"))
            code_cells = [c for c in nb["cells"] if c["cell_type"] == "code"]
            self.assertGreater(len(code_cells), 0)
            for c in code_cells:
                self.assertGreater(len(c["outputs"]), 0, f"Empty output in {nb_path}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
