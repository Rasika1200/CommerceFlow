"""
Workspace and Multi-Tenant Isolation Management Module.
Enforces workspace access control and data deletion rights.
"""

import os
import shutil
import uuid
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
from saas.db import get_db_connection

def create_workspace(name: str, owner_id: str) -> Dict[str, Any]:
    """Creates a new workspace and assigns owner membership."""
    conn = get_db_connection()
    cursor = conn.cursor()

    ws_id = f"ws_{uuid.uuid4().hex[:12]}"
    now_str = datetime.now(timezone.utc).isoformat()

    cursor.execute(
        "INSERT INTO workspaces (id, name, owner_id, created_at) VALUES (?, ?, ?, ?)",
        (ws_id, name, owner_id, now_str)
    )
    cursor.execute(
        "INSERT INTO workspace_members (workspace_id, user_id, role, joined_at) VALUES (?, ?, ?, ?)",
        (ws_id, owner_id, "OWNER", now_str)
    )

    conn.commit()
    conn.close()

    # Create workspace storage directories
    ws_dir = os.path.abspath(f"./data/saas_workspaces/{ws_id}")
    os.makedirs(os.path.join(ws_dir, "datasets"), exist_ok=True)
    os.makedirs(os.path.join(ws_dir, "quarantine"), exist_ok=True)

    return {"workspace_id": ws_id, "name": name, "owner_id": owner_id, "created_at": now_str}

def get_user_workspaces(user_id: str) -> List[Dict[str, Any]]:
    """Returns all workspaces a user belongs to."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT w.id, w.name, w.owner_id, wm.role, w.created_at
        FROM workspaces w
        JOIN workspace_members wm ON w.id = wm.workspace_id
        WHERE wm.user_id = ?
        ORDER BY w.created_at DESC
    """, (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def verify_workspace_access(user_id: str, workspace_id: str) -> bool:
    """
    Enforces multi-tenant authorization.
    Returns True if user is a valid member of workspace_id, else False.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT role FROM workspace_members WHERE workspace_id = ? AND user_id = ?",
        (workspace_id, user_id)
    )
    row = cursor.fetchone()
    conn.close()
    return row is not None

def list_workspace_datasets(workspace_id: str) -> List[Dict[str, Any]]:
    """Lists all datasets belonging to a specific workspace."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM datasets WHERE workspace_id = ? ORDER BY uploaded_at DESC",
        (workspace_id,)
    )
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def delete_workspace_dataset(user_id: str, workspace_id: str, dataset_id: str) -> bool:
    """Deletes dataset metadata and isolated physical storage files."""
    if not verify_workspace_access(user_id, workspace_id):
        raise PermissionError(f"User '{user_id}' does not have access to workspace '{workspace_id}'.")

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT storage_path, quarantine_path FROM datasets WHERE id = ? AND workspace_id = ?", (dataset_id, workspace_id))
    dataset = cursor.fetchone()
    if not dataset:
        conn.close()
        return False

    # Delete dataset record and associated jobs
    cursor.execute("DELETE FROM jobs WHERE dataset_id = ?", (dataset_id,))
    cursor.execute("DELETE FROM datasets WHERE id = ? AND workspace_id = ?", (dataset_id, workspace_id))

    conn.commit()
    conn.close()

    # Delete physical storage files
    storage_path = dataset["storage_path"]
    quarantine_path = dataset["quarantine_path"]

    if storage_path and os.path.exists(storage_path):
        try:
            if os.path.isdir(storage_path):
                shutil.rmtree(storage_path)
            else:
                os.remove(storage_path)
        except Exception:
            pass

    if quarantine_path and os.path.exists(quarantine_path):
        try:
            os.remove(quarantine_path)
        except Exception:
            pass

    return True
