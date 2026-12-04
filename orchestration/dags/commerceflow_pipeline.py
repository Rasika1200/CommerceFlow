"""
Apache Airflow 3 DAG for the CommerceFlow pipeline.

    ingest_and_validate -> dbt_staging -> dbt_marts -> dbt_snapshot -> dbt_test -> reconcile
        -> [train_late_delivery_model -> decision_analysis, score_customer_value]

Each stage is its own task, so a failure (for example a dbt test) stops downstream
work and can be retried in isolation. Runs daily at 02:00 UTC.
The project is mounted at COMMERCEFLOW_HOME (see docker-compose.yml). The store is chosen
with COMMERCEFLOW_CONFIG (default configs/olist.yml); every task builds that store's warehouse.
"""

import os
from datetime import datetime, timedelta

from airflow.providers.standard.operators.bash import BashOperator
from airflow.providers.standard.operators.python import PythonOperator
from airflow.sdk import DAG

PROJECT_DIR = os.getenv("COMMERCEFLOW_HOME", "/opt/commerceflow")
# dbt reads the warehouse location from DUCKDB_PATH, resolved from the active store config
DBT = (f"cd {PROJECT_DIR} && export DUCKDB_PATH=$(PYTHONPATH=. python -c "
       f"'from commerceflow.config import warehouse_path; print(warehouse_path())') && "
       f"dbt {{cmd}} --project-dir transformations --profiles-dir transformations")


def _ingest():
    import sys

    sys.path.insert(0, PROJECT_DIR)
    os.chdir(PROJECT_DIR)
    from ingestion.run_ingestion import run_full_ingestion

    results = run_full_ingestion()
    if len(results) != 8:
        raise RuntimeError(f"Expected the 8 data-contract tables, got {len(results)}: {list(results)}")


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
    description="Olist ELT + ML: validate -> land -> dbt -> SCD2 snapshot -> tests -> reconcile -> train/score models",
    schedule="0 2 * * *",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=5)},
    tags=["olist", "dbt", "duckdb", "data-quality", "ml"],
) as dag:
    ingest = PythonOperator(task_id="ingest_and_validate", python_callable=_ingest)
    staging = BashOperator(task_id="dbt_staging", bash_command=DBT.format(cmd="run --select staging"))
    marts = BashOperator(task_id="dbt_marts", bash_command=DBT.format(cmd="run --select intermediate marts ml"))
    snapshot = BashOperator(task_id="dbt_snapshot", bash_command=DBT.format(cmd="snapshot"))
    test = BashOperator(task_id="dbt_test", bash_command=DBT.format(cmd="test"))
    reconcile = PythonOperator(task_id="reconcile", python_callable=_reconcile)

    train_late = BashOperator(
        task_id="train_late_delivery_model",
        bash_command=f"cd {PROJECT_DIR} && PYTHONPATH=. python ml/train_late_delivery.py",
    )
    customer_value = BashOperator(
        task_id="score_customer_value",
        bash_command=f"cd {PROJECT_DIR} && PYTHONPATH=. python ml/customer_value.py",
    )

    decision = BashOperator(
        task_id="decision_analysis",
        bash_command=f"cd {PROJECT_DIR} && PYTHONPATH=. python ml/decision_policy.py",
    )

    ingest >> staging >> marts >> snapshot >> test >> reconcile >> [train_late, customer_value]
    train_late >> decision
