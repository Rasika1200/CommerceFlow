"""
Privacy-Conscious Product Analytics Module for CommerceFlow 2.0.
Tracks aggregate operational KPIs without logging user PII or raw dataset rows.
"""

from typing import Dict, Any
from saas.db import get_db_connection

def get_platform_product_analytics() -> Dict[str, Any]:
    """Calculates privacy-safe platform performance and usage metrics."""
    conn = get_db_connection()
    cursor = conn.cursor()

    total_users = cursor.execute("SELECT count(*) FROM users;").fetchone()[0]
    total_workspaces = cursor.execute("SELECT count(*) FROM workspaces;").fetchone()[0]
    total_datasets = cursor.execute("SELECT count(*) FROM datasets;").fetchone()[0]
    
    total_jobs = cursor.execute("SELECT count(*) FROM jobs;").fetchone()[0]
    successful_jobs = cursor.execute("SELECT count(*) FROM jobs WHERE status = 'COMPLETED';").fetchone()[0]
    failed_jobs = cursor.execute("SELECT count(*) FROM jobs WHERE status = 'FAILED';").fetchone()[0]
    
    avg_duration = cursor.execute("SELECT avg(duration_sec) FROM jobs WHERE status = 'COMPLETED';").fetchone()[0] or 0.0

    conn.close()

    return {
        "active_users_count": total_users,
        "active_workspaces_count": total_workspaces,
        "total_datasets_uploaded": total_datasets,
        "total_processing_jobs": total_jobs,
        "successful_jobs_count": successful_jobs,
        "failed_jobs_count": failed_jobs,
        "job_success_rate_pct": round((successful_jobs / total_jobs * 100), 2) if total_jobs > 0 else 100.0,
        "avg_time_to_first_result_sec": round(avg_duration, 3)
    }
