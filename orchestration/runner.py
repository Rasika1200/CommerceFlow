"""
CommerceFlow Production Pipeline Runner & Metrics Publisher.
Executes the end-to-end DAG workflow programmatically:
Extraction -> Validation -> Data Lake Loading -> Warehouse Landing -> dbt Staging -> dbt Marts -> Quality Gates -> Metrics Logging.
"""

import json
import os
import subprocess
import sys
import time
from datetime import UTC, datetime
from typing import Any

from commerceflow.config import load_config
from ingestion.logging_config import get_run_id, setup_logger
from ingestion.run_ingestion import run_full_ingestion

logger = setup_logger("commerceflow.orchestrator")


class PipelineOrchestrator:
    """Orchestrates end-to-end data pipeline tasks and publishes observability metrics."""

    def __init__(self, metrics_file: str | None = None):
        cfg = load_config()
        self.store = cfg.name
        self.metrics_file = metrics_file or os.path.join(cfg.artifacts_dir, "metrics_history.json")
        os.makedirs(os.path.dirname(self.metrics_file), exist_ok=True)

    def run_pipeline(self, is_incremental: bool = False) -> dict[str, Any]:
        """Executes full pipeline DAG tasks and logs metrics."""
        run_id = get_run_id()
        start_time = time.time()
        logger.info(f"Starting CommerceFlow Pipeline Run: '{run_id}' (incremental={is_incremental})")

        pipeline_metrics = {
            "run_id": run_id,
            "store": self.store,
            "started_at": datetime.now(UTC).isoformat(),
            "status": "RUNNING",
            "is_incremental": is_incremental,
            "tasks": {},
            "records_processed": 0,
            "data_quality_passed": False
        }

        try:
            # Task 1: Extract & Validate & Load to Data Lake + Warehouse Raw
            t1_start = time.time()
            logger.info("[Task 1/5] Extracting, Validating, and Landing Raw Data...")
            ingest_results = run_full_ingestion(is_incremental=is_incremental)
            t1_duration = round(time.time() - t1_start, 3)
            
            total_records = sum(r.get("records", 0) for r in ingest_results.values())
            pipeline_metrics["records_processed"] = total_records
            pipeline_metrics["tasks"]["ingestion"] = {
                "status": "SUCCESS",
                "duration_sec": t1_duration,
                "tables_ingested": len(ingest_results)
            }

            # Task 2: Run dbt Staging Models
            t2_start = time.time()
            logger.info("[Task 2/5] Running dbt Staging Transformations...")
            dbt_staging_res = self._run_command(
                "dbt run --select staging --project-dir transformations --profiles-dir transformations"
            )
            t2_duration = round(time.time() - t2_start, 3)
            pipeline_metrics["tasks"]["dbt_staging"] = {
                "status": "SUCCESS" if dbt_staging_res["returncode"] == 0 else "FAILED",
                "duration_sec": t2_duration,
                "output": dbt_staging_res["stdout"][:300]
            }
            if dbt_staging_res["returncode"] != 0:
                raise RuntimeError(f"dbt staging failed: {dbt_staging_res['stderr']}")

            # Task 3: Run dbt Intermediate & Mart Models
            t3_start = time.time()
            logger.info("[Task 3/5] Running dbt Intermediate & Mart Transformations + SCD2 snapshot...")
            dbt_marts_res = self._run_command(
                "dbt run --select intermediate marts ml --project-dir transformations --profiles-dir transformations"
                " && dbt snapshot --project-dir transformations --profiles-dir transformations"
            )
            t3_duration = round(time.time() - t3_start, 3)
            pipeline_metrics["tasks"]["dbt_marts"] = {
                "status": "SUCCESS" if dbt_marts_res["returncode"] == 0 else "FAILED",
                "duration_sec": t3_duration
            }
            if dbt_marts_res["returncode"] != 0:
                raise RuntimeError(f"dbt marts/snapshot failed: {dbt_marts_res['stdout'][-1500:]}")

            # Task 4: Run Data Quality Tests Gate
            t4_start = time.time()
            logger.info("[Task 4/5] Executing Data Quality Tests & Assertions...")
            dbt_test_res = self._run_command(
                "dbt test --project-dir transformations --profiles-dir transformations"
            )
            t4_duration = round(time.time() - t4_start, 3)
            quality_passed = (dbt_test_res["returncode"] == 0)
            pipeline_metrics["data_quality_passed"] = quality_passed
            pipeline_metrics["tasks"]["data_quality"] = {
                "status": "SUCCESS" if quality_passed else "FAILED",
                "duration_sec": t4_duration
            }
            if not quality_passed:
                failures = [ln.strip() for ln in dbt_test_res["stdout"].splitlines() if " FAIL " in ln or "ERROR" in ln]
                raise RuntimeError("Data quality tests failed: " + " | ".join(failures[:10]))

            # Task 5: Publish Pipeline Metrics & Mark Complete
            total_duration = round(time.time() - start_time, 3)
            pipeline_metrics["status"] = "SUCCESS"
            pipeline_metrics["total_duration_sec"] = total_duration
            pipeline_metrics["completed_at"] = datetime.now(UTC).isoformat()

            logger.info(f"Pipeline Run '{run_id}' COMPLETED SUCCESSFULLY in {total_duration}s")

        except Exception as e:
            total_duration = round(time.time() - start_time, 3)
            pipeline_metrics["status"] = "FAILED"
            pipeline_metrics["error"] = str(e)
            pipeline_metrics["total_duration_sec"] = total_duration
            pipeline_metrics["completed_at"] = datetime.now(UTC).isoformat()
            logger.error(f"Pipeline Run '{run_id}' FAILED after {total_duration}s: {e}")

        finally:
            self._record_metrics_history(pipeline_metrics)

        return pipeline_metrics

    def _run_command(self, cmd: str) -> dict[str, Any]:
        """Executes shell command with current virtual environment context."""
        env = os.environ.copy()
        env["PYTHONPATH"] = os.getcwd()
        res = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            env=env
        )
        return {
            "returncode": res.returncode,
            "stdout": res.stdout,
            "stderr": res.stderr
        }

    def _record_metrics_history(self, metrics: dict[str, Any]):
        history = []
        if os.path.exists(self.metrics_file):
            try:
                with open(self.metrics_file, "r") as f:
                    history = json.load(f)
            except Exception:
                history = []
        history.append(metrics)
        with open(self.metrics_file, "w") as f:
            json.dump(history, f, indent=2)

if __name__ == "__main__":
    orchestrator = PipelineOrchestrator()
    result = orchestrator.run_pipeline()
    sys.exit(0 if result["status"] == "SUCCESS" else 1)
