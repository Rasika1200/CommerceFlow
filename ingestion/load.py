"""
Data Loading Engine for CommerceFlow.
Lands validated datasets in a Hive-partitioned Parquet data lake and loads
them into the DuckDB warehouse 'raw' schema.
"""

import hashlib
import json
import os
from datetime import UTC, datetime
from typing import Any

import duckdb
import pandas as pd

from .logging_config import get_run_id, setup_logger

logger = setup_logger("commerceflow.load")

class DataLoader:
    """Lands validated data in a local Parquet data lake and the DuckDB warehouse."""

    def __init__(
        self,
        lake_dir: str | None = None,
        duckdb_path: str | None = None,
        manifest_dir: str = "./data/processed/manifests"
    ):
        self.lake_dir = lake_dir or os.getenv("DATA_LAKE_DIR", "./data/lake")
        self.duckdb_path = duckdb_path or os.getenv("DUCKDB_PATH", "./data/commerceflow.duckdb")
        self.manifest_dir = manifest_dir
        os.makedirs(self.manifest_dir, exist_ok=True)
        os.makedirs(os.path.dirname(self.duckdb_path), exist_ok=True)

    def load_to_datalake(self, df: pd.DataFrame, table_name: str) -> dict[str, Any]:
        """
        Writes the validated dataframe to the lake as ZSTD-compressed Parquet,
        Hive-partitioned by source table and ingestion date, and records a
        manifest (row count, size, SHA-256) for auditability.
        """
        today = datetime.now(UTC)
        partition_path = f"source={table_name}/ingest_date={today:%Y-%m-%d}"
        filename = f"part-{get_run_id()}.parquet"
        partition_dir = os.path.join(self.lake_dir, partition_path)
        os.makedirs(partition_dir, exist_ok=True)
        file_path = os.path.join(partition_dir, filename)

        df.to_parquet(file_path, index=False, compression="zstd")

        manifest = {
            "run_id": get_run_id(),
            "table_name": table_name,
            "partition_path": partition_path,
            "file_path": file_path,
            "file_format": "parquet",
            "record_count": len(df),
            "file_size_bytes": os.path.getsize(file_path),
            "file_sha256": self._get_file_hash(file_path),
            "timestamp": today.isoformat(),
        }
        self._save_manifest(table_name, manifest)
        logger.info(f"Lake partition written: '{file_path}' ({len(df)} rows)")
        return manifest

    def load_to_duckdb_raw(self, df: pd.DataFrame, table_name: str, allow_empty: bool = False) -> dict[str, Any]:
        """
        Loads dataframe into DuckDB under the 'raw' schema (full replace).
        With allow_empty, an empty frame still creates the table with its columns, so
        optional contract tables exist downstream even when a store has no such data.
        """
        if df.empty and not allow_empty:
            logger.info(f"Skip DuckDB loading for empty dataset '{table_name}'")
            return {"table_name": table_name, "records_loaded": 0}

        conn = duckdb.connect(self.duckdb_path)
        try:
            conn.execute("CREATE SCHEMA IF NOT EXISTS raw;")
            raw_table = f"raw.{table_name}"

            # Append ingestion metadata columns
            df_to_load = df.copy()
            df_to_load["_ingested_at"] = datetime.now(UTC)
            df_to_load["_run_id"] = get_run_id()

            # Create or replace table
            conn.register("df_temp", df_to_load)
            conn.execute(f"CREATE OR REPLACE TABLE {raw_table} AS SELECT * FROM df_temp;")
            
            row_count = conn.execute(f"SELECT COUNT(*) FROM {raw_table};").fetchone()[0]
            logger.info(f"Loaded {len(df_to_load)} records into DuckDB table '{raw_table}' (Total: {row_count})")
            return {"table_name": table_name, "records_loaded": len(df_to_load), "total_records": row_count}
        finally:
            conn.close()

    def _get_file_hash(self, filepath: str) -> str:
        sha256_hash = hashlib.sha256()
        with open(filepath, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()

    def _save_manifest(self, table_name: str, manifest: dict[str, Any]):
        filename = f"manifest_{table_name}_{get_run_id()}.json"
        manifest_path = os.path.join(self.manifest_dir, filename)
        with open(manifest_path, "w") as f:
            json.dump(manifest, f, indent=2)
