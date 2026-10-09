"""
Comprehensive Automated Unit and Multi-Tenant Security Tests for CommerceFlow 2.0 SaaS Platform.
Verifies auth, workspace isolation, dataset ingestion, background jobs, analytics, and data deletion.
"""

import os
import uuid
import shutil
import pytest
import pandas as pd
from saas.auth import register_user, authenticate_user, decode_access_token
from saas.workspace import create_workspace, get_user_workspaces, verify_workspace_access, delete_workspace_dataset
from saas.ingest import GeneralizedIngestionEngine
from saas.worker import submit_background_job, get_job_status
from saas.analytics import query_tenant_analytics

def test_user_registration_and_auth(tmp_path):
    user_email = f"user_{uuid.uuid4().hex[:8]}@example.com"
    reg = register_user(user_email, "SecurePassword123!", "Test User")
    assert reg["email"] == user_email
    assert "access_token" in reg
    assert reg["default_workspace_id"].startswith("ws_")

    auth = authenticate_user(user_email, "SecurePassword123!")
    assert auth["user_id"] == reg["user_id"]

    payload = decode_access_token(auth["access_token"])
    assert payload["sub"] == reg["user_id"]

def test_multi_tenant_workspace_isolation():
    u1_email = f"tenant1_{uuid.uuid4().hex[:8]}@example.com"
    u2_email = f"tenant2_{uuid.uuid4().hex[:8]}@example.com"
    user1 = register_user(u1_email, "Password123!", "Tenant One")
    user2 = register_user(u2_email, "Password123!", "Tenant Two")

    ws1_id = user1["default_workspace_id"]
    ws2_id = user2["default_workspace_id"]

    # User 1 should access WS 1, but NOT WS 2
    assert verify_workspace_access(user1["user_id"], ws1_id) is True
    assert verify_workspace_access(user1["user_id"], ws2_id) is False

    # User 2 should access WS 2, but NOT WS 1
    assert verify_workspace_access(user2["user_id"], ws2_id) is True
    assert verify_workspace_access(user2["user_id"], ws1_id) is False

def test_generalized_csv_ingestion(tmp_path):
    ingest_email = f"ingest_{uuid.uuid4().hex[:8]}@example.com"
    user = register_user(ingest_email, "Password123!", "Ingest User")
    ws_id = user["default_workspace_id"]

    csv_file = tmp_path / "sample_sales.csv"
    df_sample = pd.DataFrame([
        {"item": "Laptop", "category": "Tech", "price": 1200.0, "qty": 2},
        {"item": "Mouse", "category": "Tech", "price": 25.0, "qty": 5},
        {"item": "Desk", "category": "Furniture", "price": 300.0, "qty": 1}
    ])
    df_sample.to_csv(csv_file, index=False)

    engine = GeneralizedIngestionEngine(workspace_id=ws_id)
    res = engine.process_file_upload(str(csv_file), "sample_sales.csv")

    assert res["record_count"] == 3
    assert res["column_count"] == 4
    assert res["null_rate"] == 0.0
    assert os.path.exists(res["storage_path"])

    # Query analytics
    analytics = query_tenant_analytics(
        workspace_id=ws_id,
        dataset_id=res["dataset_id"],
        group_by_col="category",
        agg_col="price",
        agg_func="SUM"
    )
    assert analytics["record_count"] == 2 # Tech and Furniture
    assert len(analytics["results"]) == 2

    # Background Job
    job = submit_background_job(ws_id, res["dataset_id"])
    assert job["status"] in ["PENDING", "RUNNING", "COMPLETED"]

    # Delete dataset
    deleted = delete_workspace_dataset(user["user_id"], ws_id, res["dataset_id"])
    assert deleted is True
    assert not os.path.exists(res["storage_path"])
