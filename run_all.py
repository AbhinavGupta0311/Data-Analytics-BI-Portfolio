"""
Master pipeline runner for both Data Analytics & BI Portfolio projects.
Executes raw data generation, ETL cleaning, SQLite loading, EDA/charts,
Excel/dashboard generation, and automated MIS reporting end-to-end.
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

SCRIPTS = [
    ROOT / "project_1_retail_revenue_intelligence" / "src" / "00_generate_raw_data.py",
    ROOT / "project_1_retail_revenue_intelligence" / "src" / "01_data_cleaning_etl.py",
    ROOT / "project_1_retail_revenue_intelligence" / "src" / "02_eda_rfm_cohort_analysis.py",
    ROOT / "project_1_retail_revenue_intelligence" / "src" / "03_build_excel_and_dashboard.py",
    ROOT / "project_1_retail_revenue_intelligence" / "src" / "04_automated_mis_reporting.py",
    ROOT / "project_2_saas_churn_unit_economics" / "src" / "00_generate_saas_data.py",
    ROOT / "project_2_saas_churn_unit_economics" / "src" / "01_saas_etl_cleaning.py",
    ROOT / "project_2_saas_churn_unit_economics" / "src" / "02_churn_unit_economics_eda.py",
    ROOT / "project_2_saas_churn_unit_economics" / "src" / "03_build_excel_and_dashboard.py",
    ROOT / "project_2_saas_churn_unit_economics" / "src" / "04_automated_mis_reporting.py",
]


def main() -> None:
    for script in SCRIPTS:
        print(f"\n==> Running {script.relative_to(ROOT)}")
        subprocess.run([sys.executable, str(script)], check=True)
    print("\nAll Project 1 and Project 2 pipelines completed successfully.")


if __name__ == "__main__":
    main()
