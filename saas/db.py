"""
SaaS Metadata Database Management Module.
Handles SQLite/DuckDB initialization, migrations, and tenant isolation queries.
"""

import os
import sqlite3
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone

SAAS_DB_PATH = os.getenv("SAAS_DB_PATH", "./data/saas_metadata.db")

def get_db_connection() -> sqlite3.Connection:
    """Returns a SQLite connection with dict row factory."""
    os.makedirs(os.path.dirname(SAAS_DB_PATH), exist_ok=True)
    conn = sqlite3.connect(SAAS_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_saas_db():
    """Initializes metadata database schemas and tables."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. Users Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id TEXT PRIMARY KEY,
        email TEXT UNIQUE NOT NULL,
        hashed_password TEXT NOT NULL,
        full_name TEXT NOT NULL,
        created_at TEXT NOT NULL
    );
    """)

    # 2. Workspaces Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS workspaces (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        owner_id TEXT NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY (owner_id) REFERENCES users(id)
    );
    """)

    # 3. Workspace Members Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS workspace_members (
        workspace_id TEXT NOT NULL,
        user_id TEXT NOT NULL,
        role TEXT NOT NULL,
        joined_at TEXT NOT NULL,
        PRIMARY KEY (workspace_id, user_id),
        FOREIGN KEY (workspace_id) REFERENCES workspaces(id),
        FOREIGN KEY (user_id) REFERENCES users(id)
    );
    """)

    # 4. Datasets Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS datasets (
        id TEXT PRIMARY KEY,
        workspace_id TEXT NOT NULL,
        name TEXT NOT NULL,
        original_filename TEXT NOT NULL,
        file_format TEXT NOT NULL,
        record_count INTEGER NOT NULL,
        column_count INTEGER NOT NULL,
        null_rate REAL NOT NULL,
        duplicate_count INTEGER NOT NULL,
        storage_path TEXT NOT NULL,
        quarantine_path TEXT,
        schema_json TEXT NOT NULL,
        uploaded_at TEXT NOT NULL,
        FOREIGN KEY (workspace_id) REFERENCES workspaces(id)
    );
    """)

    # 5. Jobs Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS jobs (
        id TEXT PRIMARY KEY,
        workspace_id TEXT NOT NULL,
        dataset_id TEXT,
        job_type TEXT NOT NULL,
        status TEXT NOT NULL,
        records_processed INTEGER DEFAULT 0,
        error_message TEXT,
        duration_sec REAL DEFAULT 0.0,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY (workspace_id) REFERENCES workspaces(id)
    );
    """)

    # 6. Dashboards Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS dashboards (
        id TEXT PRIMARY KEY,
        workspace_id TEXT NOT NULL,
        name TEXT NOT NULL,
        description TEXT,
        config_json TEXT NOT NULL,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY (workspace_id) REFERENCES workspaces(id)
    );
    """)

    # 7. Activities Table (Human-Friendly Audit & Activity Log)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS activities (
        id TEXT PRIMARY KEY,
        workspace_id TEXT NOT NULL,
        user_id TEXT,
        action TEXT NOT NULL,
        description TEXT NOT NULL,
        status TEXT NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY (workspace_id) REFERENCES workspaces(id)
    );
    """)

    conn.commit()
    conn.close()

# Activity Logging Helper
def log_activity(workspace_id: str, action: str, description: str, user_id: Optional[str] = None, status: str = "Completed"):
    """Records a human-readable activity log entry."""
    import uuid
    conn = get_db_connection()
    cursor = conn.cursor()
    act_id = f"act_{uuid.uuid4().hex[:12]}"
    now_str = datetime.now(timezone.utc).isoformat()
    cursor.execute("""
        INSERT INTO activities (id, workspace_id, user_id, action, description, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (act_id, workspace_id, user_id or "system", action, description, status, now_str))
    conn.commit()
    conn.close()

def get_workspace_activities(workspace_id: str, limit: int = 30) -> List[Dict[str, Any]]:
    """Retrieves recent user-friendly activities for a workspace."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM activities WHERE workspace_id = ? ORDER BY created_at DESC LIMIT ?
    """, (workspace_id, limit))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

# Dashboard Persistence Helpers
def save_dashboard(workspace_id: str, name: str, description: str, config_json: str, dashboard_id: Optional[str] = None) -> Dict[str, Any]:
    """Creates or updates a saved visual dashboard."""
    import uuid
    conn = get_db_connection()
    cursor = conn.cursor()
    now_str = datetime.now(timezone.utc).isoformat()
    
    if dashboard_id:
        cursor.execute("SELECT id FROM dashboards WHERE id = ? AND workspace_id = ?", (dashboard_id, workspace_id))
        if cursor.fetchone():
            cursor.execute("""
                UPDATE dashboards SET name = ?, description = ?, config_json = ?, updated_at = ?
                WHERE id = ? AND workspace_id = ?
            """, (name, description, config_json, now_str, dashboard_id, workspace_id))
            conn.commit()
            conn.close()
            return {"id": dashboard_id, "name": name, "status": "UPDATED"}

    new_id = f"dash_{uuid.uuid4().hex[:12]}"
    cursor.execute("""
        INSERT INTO dashboards (id, workspace_id, name, description, config_json, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (new_id, workspace_id, name, description, config_json, now_str, now_str))
    conn.commit()
    conn.close()
    return {"id": new_id, "name": name, "status": "CREATED"}

def list_workspace_dashboards(workspace_id: str) -> List[Dict[str, Any]]:
    """Returns all saved dashboards in a workspace."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM dashboards WHERE workspace_id = ? ORDER BY updated_at DESC
    """, (workspace_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_dashboard(dashboard_id: str, workspace_id: str) -> Optional[Dict[str, Any]]:
    """Fetches a specific dashboard by ID with workspace security verification."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM dashboards WHERE id = ? AND workspace_id = ?
    """, (dashboard_id, workspace_id))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def delete_dashboard(dashboard_id: str, workspace_id: str) -> bool:
    """Deletes a dashboard by ID within an authorized workspace."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM dashboards WHERE id = ? AND workspace_id = ?", (dashboard_id, workspace_id))
    affected = cursor.rowcount
    conn.commit()
    conn.close()
    return affected > 0

# Initialize DB tables on import
init_saas_db()
