"""TASK-3: Data Quality DAG

Catalog Validation -> Rule Validation -> Report Generation
"""

import sys
from datetime import datetime
from pathlib import Path

from airflow.sdk import dag, task

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipelines import catalog, config, quality  # noqa: E402


@dag(
    dag_id="data_quality",
    description="Check the product catalog and write a quality report",
    schedule="@daily",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    tags=["fashionbuddy", "week3"],
)
def data_quality():

    @task
    def catalog_validation():
        rows = catalog.read_catalog()
        return {"total": len(rows), "checks": quality.catalog_checks(rows)}

    @task
    def rule_validation(catalog_result):
        rows = catalog.read_catalog()
        return {**catalog_result, "rules": quality.rule_checks(rows)}

    @task
    def report_generation(result):
        counts = quality.write_report(
            result["total"], result["checks"], result["rules"]
        )
        print(f"Checks: {counts}. Reports are in {config.REPORTS_DIR}")
        # The report is written first, then the run is marked failed on real errors.
        if counts.get("FAILED"):
            raise ValueError(f"{counts['FAILED']} data quality checks failed")
        return counts

    report_generation(rule_validation(catalog_validation()))


data_quality()
