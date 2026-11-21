"""
Apache Airflow 3 DAG for the CommerceFlow pipeline.

    ingest_and_validate -> dbt_staging -> dbt_marts -> dbt_snapshot -> dbt_test -> reconcile

Each stage is its own task, so a failure (for example a dbt test) stops downstream
work and can be retried in isolation. Runs daily at 02:00 UTC.
The project is mounted at COMMERCEFLOW_HOME (see docker-compose.yml).
"""

import os
from datetime import datetime, timedelta

from airflow.providers.standard.operators.bash import BashOperator
from airflow.providers.standard.operators.python import PythonOperator
from airflow.sdk import DAG

PROJECT_DIR = os.getenv("COMMERCEFLOW_HOME", "/opt/commerceflow")
DBT = f"cd {PROJECT_DIR} && dbt {{cmd}} --project-dir transformations --profiles-dir transformations"


def _ingest():
    import sys

    sys.path.insert(0, PROJECT_DIR)
    os.chdir(PROJECT_DIR)
    from ingestion.run_ingestion import run_full_ingestion

    results = run_full_ingestion()
    if len(results) != 8:
        raise RuntimeError(f"Expected 8 Olist tables, ingested {len(results)}: {list(results)}")


def _reconcile():
    import sys

    sys.path.insert(0, PROJECT_DIR)
    os.chdir(PROJECT_DIR)
    from tests.data_quality.reconciliation import run_data_reconciliation

    report = run_data_reconciliation()
    if report["status"] != "PASSED":
        raise RuntimeError(f"Reconciliation failed: {report}")


with DAG(
    dag_id="commerceflow_pipeline",
    description="Olist ELT: validate -> land -> dbt models -> SCD2 snapshot -> tests -> reconciliation",
    schedule="0 2 * * *",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=5)},
    tags=["olist", "dbt", "duckdb", "data-quality"],
) as dag:
    ingest = PythonOperator(task_id="ingest_and_validate", python_callable=_ingest)
    staging = BashOperator(task_id="dbt_staging", bash_command=DBT.format(cmd="run --select staging"))
    marts = BashOperator(task_id="dbt_marts", bash_command=DBT.format(cmd="run --select intermediate marts"))
    snapshot = BashOperator(task_id="dbt_snapshot", bash_command=DBT.format(cmd="snapshot"))
    test = BashOperator(task_id="dbt_test", bash_command=DBT.format(cmd="test"))
    reconcile = PythonOperator(task_id="reconcile", python_callable=_reconcile)

    ingest >> staging >> marts >> snapshot >> test >> reconcile
