"""
Generalized Dataset Ingestion and Profiling Engine for CommerceFlow 2.0.
Handles CSV and Excel uploads with file-size limits, schema inference,
missing-value profiling, duplicate detection, quarantine isolation, and Parquet storage.
"""

import os
import json
import uuid
import pandas as pd
import numpy as np
from typing import Dict, Any, Tuple, Optional
from datetime import datetime, timezone
from saas.db import get_db_connection

MAX_FILE_SIZE_BYTES = int(os.getenv("MAX_FILE_SIZE_MB", "50")) * 1024 * 1024

class GeneralizedIngestionEngine:
    """Ingests, profiles, validates, and stores user-uploaded CSV/Excel datasets."""

    def __init__(self, workspace_id: str, max_size_bytes: int = MAX_FILE_SIZE_BYTES):
        self.workspace_id = workspace_id
        self.max_size_bytes = max_size_bytes
        self.workspace_dir = os.path.abspath(f"./data/saas_workspaces/{self.workspace_id}")
        self.datasets_dir = os.path.join(self.workspace_dir, "datasets")
        self.quarantine_dir = os.path.join(self.workspace_dir, "quarantine")
        
        os.makedirs(self.datasets_dir, exist_ok=True)
        os.makedirs(self.quarantine_dir, exist_ok=True)

    def process_file_upload(
        self,
        file_path: str,
        original_filename: str,
        dataset_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Processes uploaded CSV/Excel file, infers schema, calculates profile metrics,
        stores Parquet dataset, and registers dataset in metadata DB.
        """
        file_size = os.path.getsize(file_path)
        if file_size > self.max_size_bytes:
            raise ValueError(f"File size ({file_size / (1024*1024):.2f}MB) exceeds maximum limit of {self.max_size_bytes / (1024*1024):.0f}MB.")

        ext = os.path.splitext(original_filename)[1].lower()
        if ext not in [".csv", ".xlsx", ".xls"]:
            raise ValueError(f"Unsupported file format '{ext}'. Only CSV and Excel (.xlsx, .xls) files are supported.")

        # Read file into DataFrame
        try:
            if ext == ".csv":
                df = pd.read_csv(file_path, low_memory=False)
            else:
                df = pd.read_excel(file_path)
        except Exception as e:
            raise ValueError(f"Failed to parse upload file '{original_filename}': {e}")

        if df.empty:
            raise ValueError(f"Uploaded file '{original_filename}' is empty.")

        # 1. Profile dataset
        record_count = len(df)
        column_count = len(df.columns)
        null_counts = df.isnull().sum().to_dict()
        total_cells = record_count * column_count
        total_nulls = sum(null_counts.values())
        null_rate = round((total_nulls / total_cells) * 100, 2) if total_cells > 0 else 0.0
        duplicate_count = int(df.duplicated().sum())

        # 2. Schema Inference
        schema_info = {}
        for col in df.columns:
            dtype_str = str(df[col].dtype)
            sample_val = str(df[col].dropna().iloc[0]) if not df[col].dropna().empty else None
            schema_info[str(col)] = {
                "dtype": dtype_str,
                "null_count": int(null_counts[col]),
                "null_pct": round((null_counts[col] / record_count) * 100, 2) if record_count > 0 else 0.0,
                "sample_value": sample_val
            }

        # 3. Save as Parquet dataset in tenant storage
        dataset_id = f"ds_{uuid.uuid4().hex[:12]}"
        ds_storage_dir = os.path.join(self.datasets_dir, dataset_id)
        os.makedirs(ds_storage_dir, exist_ok=True)
        parquet_path = os.path.join(ds_storage_dir, "data.parquet")

        df.to_parquet(parquet_path, index=False)

        # 4. Handle Quarantine for bad/corrupt rows if any
        quarantine_path = None
        if duplicate_count > 0 or total_nulls > 0:
            quarantine_path = os.path.join(self.quarantine_dir, f"{dataset_id}_quarantine.csv")
            bad_mask = df.duplicated() | df.isnull().any(axis=1)
            quarantined_df = df[bad_mask].copy()
            if not quarantined_df.empty:
                quarantined_df.to_csv(quarantine_path, index=False)

        # 5. Register in metadata DB
        name = dataset_name or os.path.splitext(original_filename)[0]
        now_str = datetime.now(timezone.utc).isoformat()

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO datasets (
                id, workspace_id, name, original_filename, file_format,
                record_count, column_count, null_rate, duplicate_count,
                storage_path, quarantine_path, schema_json, uploaded_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            dataset_id, self.workspace_id, name, original_filename, ext,
            record_count, column_count, null_rate, duplicate_count,
            parquet_path, quarantine_path, json.dumps(schema_info), now_str
        ))
        conn.commit()
        conn.close()

        # Preview first 10 rows
        preview_rows = df.head(10).to_dict(orient="records")

        return {
            "dataset_id": dataset_id,
            "workspace_id": self.workspace_id,
            "name": name,
            "original_filename": original_filename,
            "file_format": ext,
            "record_count": record_count,
            "column_count": column_count,
            "null_rate": null_rate,
            "duplicate_count": duplicate_count,
            "storage_path": parquet_path,
            "quarantine_path": quarantine_path,
            "schema": schema_info,
            "preview_rows": preview_rows,
            "uploaded_at": now_str
        }
