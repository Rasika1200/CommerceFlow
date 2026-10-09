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

    conn.commit()
    conn.close()

# Initialize DB tables on import
init_saas_db()
