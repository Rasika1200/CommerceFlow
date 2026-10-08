"""
Apache Airflow DAG definition for CommerceFlow end-to-end data pipeline.
Orchestrates raw data ingestion, S3 data lake storage, Snowflake loading,
dbt staging and marts transformations, data quality testing, and observability publishing.
"""

from datetime import datetime, timedelta
import os
import sys

# Airflow imports
try:
    from airflow import DAG
    from airflow.operators.python import PythonOperator
    from airflow.operators.bash import BashOperator
    from airflow.utils.dates import days_ago
    AIRFLOW_AVAILABLE = True
except ImportError:
    AIRFLOW_AVAILABLE = False

default_args = {
    "owner": "commerceflow_data_team",
    "depends_on_past": False,
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}

if AIRFLOW_AVAILABLE:
    dag = DAG(
        "commerceflow_pipeline",
        default_args=default_args,
        description="End-to-end e-commerce ETL/ELT pipeline with dbt and data quality gates",
        schedule_interval="0 2 * * *", # Daily at 02:00 UTC
        start_date=days_ago(1),
        catchup=False,
        tags=["e-commerce", "dbt", "snowflake", "data-quality"],
    )

    def extract_and_load_task():
        from orchestration.runner import PipelineOrchestrator
        orchestrator = PipelineOrchestrator()
        metrics = orchestrator.run_pipeline()
        if metrics["status"] != "SUCCESS":
            raise RuntimeError(f"Pipeline failed: {metrics.get('error')}")

    run_pipeline = PythonOperator(
        task_id="execute_commerceflow_dag",
        python_callable=extract_and_load_task,
        dag=dag,
    )
