"""
Tests for CommerceFlow 3.0 Dashboard Builder, Activity Feed, and Sample Data.
Verifies persistence, multi-tenant isolation, and sample dataset ingestion.
"""

import pytest
import os
import json
import uuid
from saas.db import (
    init_saas_db,
    save_dashboard,
    list_workspace_dashboards,
    get_dashboard,
    delete_dashboard,
    log_activity,
    get_workspace_activities
)
from saas.auth import register_user
from saas.workspace import create_workspace, list_workspace_datasets
from saas.sample_data import load_sample_dataset_into_workspace, generate_sample_sales_dataframe

@pytest.fixture(scope="module", autouse=True)
def setup_db():
    init_saas_db()

def test_dashboard_crud_and_isolation():
    # Setup test users and workspaces
    uid = uuid.uuid4().hex[:6]
    user_a = register_user(f"dash_user_a_{uid}@example.com", "SecurePass123!", "Dashboard User A")
    ws_a = user_a["default_workspace_id"]
    
    user_b = register_user(f"dash_user_b_{uid}@example.com", "SecurePass123!", "Dashboard User B")
    ws_b = user_b["default_workspace_id"]

    # 1. Save Dashboard in Workspace A
    config = {
        "title": "Executive Revenue Overview",
        "kpis": [
            {"label": "Total Revenue", "value": "$124,500"},
            {"label": "Total Orders", "value": "1,200"}
        ],
        "charts": [
            {"name": "Monthly Sales", "type": "bar", "compare_by": "Region", "measure": "Sales"}
        ]
    }
    dash_meta = save_dashboard(
        workspace_id=ws_a,
        name="Executive Revenue",
        description="Key quarterly indicators",
        config_json=json.dumps(config)
    )
    assert dash_meta["status"] == "CREATED"
    dash_id = dash_meta["id"]

    # 2. List Dashboards in Workspace A
    dashboards_a = list_workspace_dashboards(ws_a)
    assert len(dashboards_a) >= 1
    assert any(d["id"] == dash_id for d in dashboards_a)

    # 3. Fetch Dashboard in Workspace A
    fetched = get_dashboard(dash_id, ws_a)
    assert fetched is not None
    assert fetched["name"] == "Executive Revenue"
    loaded_config = json.loads(fetched["config_json"])
    assert loaded_config["title"] == "Executive Revenue Overview"

    # 4. Multi-Tenant Isolation: Workspace B cannot access Workspace A's dashboard
    isolated_fetch = get_dashboard(dash_id, ws_b)
    assert isolated_fetch is None

    # 5. Update Dashboard
    config["title"] = "Updated Executive Revenue Overview"
    updated_meta = save_dashboard(
        workspace_id=ws_a,
        name="Updated Executive Revenue",
        description="Updated description",
        config_json=json.dumps(config),
        dashboard_id=dash_id
    )
    assert updated_meta["status"] == "UPDATED"
    updated_fetch = get_dashboard(dash_id, ws_a)
    assert updated_fetch["name"] == "Updated Executive Revenue"

    # 6. Delete Dashboard
    assert delete_dashboard(dash_id, ws_a) is True
    assert get_dashboard(dash_id, ws_a) is None

def test_activity_logging_and_retrieval():
    uid = uuid.uuid4().hex[:6]
    user = register_user(f"activity_user_{uid}@example.com", "SecurePass123!", "Activity User")
    ws_id = user["default_workspace_id"]

    log_activity(
        workspace_id=ws_id,
        action="Dataset Uploaded",
        description="Quarterly Sales CSV processed successfully",
        user_id=user["user_id"],
        status="Completed"
    )

    activities = get_workspace_activities(ws_id)
    assert len(activities) >= 1
    latest = activities[0]
    assert latest["action"] == "Dataset Uploaded"
    assert "Quarterly Sales" in latest["description"]
    assert latest["status"] == "Completed"

def test_sample_dataset_generation_and_loading():
    # Test DataFrame generation
    df = generate_sample_sales_dataframe(50)
    assert len(df) == 50
    assert "Total Sales ($)" in df.columns
    assert "Product Category" in df.columns
    assert "Region" in df.columns

    # Test loading into workspace
    uid = uuid.uuid4().hex[:6]
    user = register_user(f"sample_demo_user_{uid}@example.com", "SecurePass123!", "Demo User")
    ws_id = user["default_workspace_id"]

    res = load_sample_dataset_into_workspace(ws_id, user["user_id"])
    assert res["record_count"] == 500
    assert res["column_count"] > 10

    # Verify dataset exists in workspace
    datasets = list_workspace_datasets(ws_id)
    assert len(datasets) >= 1
    assert any(d["name"] == "Global Retail & E-Commerce Sample" for d in datasets)

    # Verify activity was logged
    acts = get_workspace_activities(ws_id)
    assert any(a["action"] == "Sample Dataset Loaded" for a in acts)
