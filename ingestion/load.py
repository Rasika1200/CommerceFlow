"""
Data Loading Engine for CommerceFlow.
Handles uploading raw datasets to AWS S3 Data Lake (Parquet/CSV partitioned by date)
and loading into the Cloud Data Warehouse (Snowflake / DuckDB local adapter).
"""

import os
import json
import hashlib
from datetime import datetime, timezone
from typing import Dict, Any, Optional
import pandas as pd
import duckdb
from .logging_config import setup_logger, get_run_id

logger = setup_logger("commerceflow.load")

class DataLoader:
    """Loads extracted data into S3 Data Lake and Data Warehouse."""

    def __init__(
        self,
        s3_bucket: Optional[str] = None,
        duckdb_path: Optional[str] = None,
        manifest_dir: str = "./data/processed/manifests"
    ):
        self.s3_bucket = s3_bucket or os.getenv("S3_BUCKET_NAME", "commerceflow-data-lake")
        self.duckdb_path = duckdb_path or os.getenv("DUCKDB_PATH", "./data/commerceflow.duckdb")
        self.manifest_dir = manifest_dir
        os.makedirs(self.manifest_dir, exist_ok=True)
        os.makedirs(os.path.dirname(self.duckdb_path), exist_ok=True)

    def load_to_s3_datalake(
        self,
        df: pd.DataFrame,
        table_name: str,
        file_format: str = "parquet"
    ) -> Dict[str, Any]:
        """
        Uploads dataframe to S3 partitioned by source and ingestion date.
        If AWS credentials are unavailable or local mode is active, saves to local data lake directory.
        """
        today = datetime.now(timezone.utc)
        partition_path = f"raw/{table_name}/{today.year}/{today.month:02d}/{today.day:02d}"
        filename = f"{table_name}_{get_run_id()}.{file_format}"
        s3_key = f"{partition_path}/{filename}"

        local_lake_dir = os.path.join("./data/processed/s3_lake", partition_path)
        os.makedirs(local_lake_dir, exist_ok=True)
        local_file_path = os.path.join(local_lake_dir, filename)

        # Write locally first
        if file_format == "parquet":
            df.to_parquet(local_file_path, index=False)
        else:
            df.to_csv(local_file_path, index=False)

        file_size = os.path.getsize(local_file_path)
        file_hash = self._get_file_hash(local_file_path)

        # Attempt AWS S3 upload if boto3 credentials are valid
        s3_uploaded = False
        aws_key_id = os.getenv("AWS_ACCESS_KEY_ID")
        if aws_key_id and aws_key_id != "mock_access_key":
            try:
                import boto3
                s3_client = boto3.client(
                    "s3",
                    region_name=os.getenv("AWS_REGION", "us-east-1"),
                    aws_access_key_id=aws_key_id,
                    aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY")
                )
                s3_client.upload_file(local_file_path, self.s3_bucket, s3_key)
                s3_uploaded = True
                logger.info(f"Uploaded 's3://{self.s3_bucket}/{s3_key}'")
            except Exception as e:
                logger.warning(f"S3 upload fallback to local storage for '{s3_key}': {e}")
        else:
            logger.info(f"Local Data Lake saved: '{local_file_path}' (S3 Mock active)")

        manifest = {
            "run_id": get_run_id(),
            "table_name": table_name,
            "partition_path": partition_path,
            "s3_bucket": self.s3_bucket,
            "s3_key": s3_key,
            "local_path": local_file_path,
            "file_format": file_format,
            "record_count": len(df),
            "file_size_bytes": file_size,
            "file_sha256": file_hash,
            "s3_uploaded": s3_uploaded,
            "timestamp": today.isoformat() + "Z"
        }

        self._save_manifest(table_name, manifest)
        return manifest

    def load_to_duckdb_raw(self, df: pd.DataFrame, table_name: str) -> Dict[str, Any]:
        """
        Loads dataframe into DuckDB under the 'raw' schema.
        Replaces or appends data for raw landing zone.
        """
        if df.empty:
            logger.info(f"Skip DuckDB loading for empty dataset '{table_name}'")
            return {"table_name": table_name, "records_loaded": 0}

        conn = duckdb.connect(self.duckdb_path)
        try:
            conn.execute("CREATE SCHEMA IF NOT EXISTS raw;")
            raw_table = f"raw.{table_name}"

            # Append ingestion metadata columns
            df_to_load = df.copy()
            df_to_load["_ingested_at"] = datetime.now(timezone.utc)
            df_to_load["_run_id"] = get_run_id()

            # Create or replace table
            conn.register("df_temp", df_to_load)
            conn.execute(f"CREATE TABLE IF NOT EXISTS {raw_table} AS SELECT * FROM df_temp WHERE 1=0;")
            
            # Check if schema matches or needs overwrite
            conn.execute(f"CREATE OR REPLACE TABLE {raw_table} AS SELECT * FROM df_temp;")
            
            row_count = conn.execute(f"SELECT COUNT(*) FROM {raw_table};").fetchone()[0]
            logger.info(f"Loaded {len(df_to_load)} records into DuckDB table '{raw_table}' (Total: {row_count})")
            return {"table_name": table_name, "records_loaded": len(df_to_load), "total_records": row_count}
        finally:
            conn.close()

    def generate_snowflake_ddl(self, df: pd.DataFrame, table_name: str) -> str:
        """Generates Snowflake CREATE TABLE DDL matching source schema."""
        type_mapping = {
            "int64": "NUMBER(38,0)",
            "float64": "FLOAT",
            "bool": "BOOLEAN",
            "datetime64[ns]": "TIMESTAMP_NTZ",
            "object": "VARCHAR"
        }
        
        columns_ddl = []
        for col, dtype in df.dtypes.items():
            sf_type = type_mapping.get(str(dtype), "VARCHAR")
            columns_ddl.append(f'  "{col.upper()}" {sf_type}')
            
        columns_ddl.append('  "_INGESTED_AT" TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()')
        columns_ddl.append('  "_RUN_ID" VARCHAR')

        ddl = f"CREATE TABLE IF NOT EXISTS RAW.{table_name.upper()} (\n" + ",\n".join(columns_ddl) + "\n);"
        return ddl

    def _get_file_hash(self, filepath: str) -> str:
        sha256_hash = hashlib.sha256()
        with open(filepath, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()

    def _save_manifest(self, table_name: str, manifest: Dict[str, Any]):
        filename = f"manifest_{table_name}_{get_run_id()}.json"
        manifest_path = os.path.join(self.manifest_dir, filename)
        with open(manifest_path, "w") as f:
            json.dump(manifest, f, indent=2)
