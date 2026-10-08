"""
Data Extraction Engine for CommerceFlow.
Handles CSV dataset extraction, REST API data ingestion with retries,
batch processing, and incremental watermark filtering.
"""

import os
import time
from typing import Dict, Any, List, Optional, Generator
import pandas as pd
import requests
from .logging_config import setup_logger, get_run_id
from .validate import DataValidator, TABLE_SCHEMAS
from .incremental import WatermarkManager, filter_incremental_data

logger = setup_logger("commerceflow.extract")

class DataExtractor:
    """Extracts raw dataset files and simulated API feeds with retry resilience."""

    def __init__(
        self,
        raw_dir: str = None,
        chunk_size: int = 10000,
        max_retries: int = 3,
        backoff_factor: float = 1.0
    ):
        self.raw_dir = raw_dir or os.getenv("DATA_RAW_DIR", "./data/raw")
        self.chunk_size = chunk_size
        self.max_retries = max_retries
        self.backoff_factor = backoff_factor
        self.validator = DataValidator()
        self.watermark_mgr = WatermarkManager()

    def extract_table(
        self,
        table_name: str,
        is_incremental: bool = False
    ) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """
        Extracts a single table from CSV file in raw_dir, validates it, and applies incremental filtering.
        Returns: (validated_df, extraction_metadata)
        """
        start_time = time.time()
        filename = f"{table_name}.csv" if not table_name.endswith(".csv") else table_name
        clean_table_name = filename.replace(".csv", "")
        file_path = os.path.join(self.raw_dir, filename)

        metadata = {
            "source_name": filename,
            "table_name": clean_table_name,
            "run_id": get_run_id(),
            "extracted_at": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "records_read": 0,
            "records_valid": 0,
            "records_rejected": 0,
            "execution_duration_sec": 0.0,
            "is_incremental": is_incremental,
            "high_watermark": None
        }

        if not os.path.exists(file_path):
            error_msg = f"Source CSV file not found at '{file_path}'"
            logger.error(error_msg)
            metadata["error"] = error_msg
            return pd.DataFrame(), metadata

        # Execute extraction with retry resilience
        raw_df = None
        for attempt in range(1, self.max_retries + 1):
            try:
                logger.info(f"Extracting '{filename}' (Attempt {attempt}/{self.max_retries})...")
                raw_df = pd.read_csv(file_path, low_memory=False)
                break
            except Exception as e:
                logger.warning(f"Error reading '{filename}': {e}")
                if attempt == self.max_retries:
                    metadata["error"] = str(e)
                    return pd.DataFrame(), metadata
                time.sleep(self.backoff_factor * (2 ** (attempt - 1)))

        metadata["records_read"] = len(raw_df)

        # Apply Incremental Filter if requested
        if is_incremental:
            schema = TABLE_SCHEMAS.get(clean_table_name, {})
            ts_cols = schema.get("timestamp_cols", [])
            ts_col = ts_cols[0] if ts_cols else None
            
            if ts_col and ts_col in raw_df.columns:
                last_wm = self.watermark_mgr.get_watermark(clean_table_name)
                raw_df = filter_incremental_data(raw_df, ts_col, last_wm)

        # Validate extracted dataframe
        valid_df, _, val_metrics = self.validator.validate(raw_df, clean_table_name)

        # Calculate high watermark from validated dataset
        high_wm = None
        schema = TABLE_SCHEMAS.get(clean_table_name, {})
        ts_cols = schema.get("timestamp_cols", [])
        if ts_cols and ts_cols[0] in valid_df.columns and not valid_df.empty:
            valid_ts = pd.to_datetime(valid_df[ts_cols[0]], errors="coerce")
            if not valid_ts.dropna().empty:
                high_wm = valid_ts.max().strftime("%Y-%m-%d %H:%M:%S")

        metadata["records_valid"] = val_metrics.get("records_written", 0)
        metadata["records_rejected"] = val_metrics.get("records_rejected", 0)
        metadata["high_watermark"] = high_wm
        metadata["execution_duration_sec"] = round(time.time() - start_time, 4)

        if high_wm:
            self.watermark_mgr.update_watermark(clean_table_name, high_wm, metadata["records_valid"])

        logger.info(f"Extracted '{clean_table_name}'", extra={"metrics": metadata})
        return valid_df, metadata

    def extract_api_endpoint(self, url: str, params: Optional[Dict[str, Any]] = None) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """Simulates REST API extraction with retry logic and error handling."""
        start_time = time.time()
        metadata = {
            "source_type": "REST_API",
            "url": url,
            "run_id": get_run_id(),
            "status": "FAILED"
        }
        
        for attempt in range(1, self.max_retries + 1):
            try:
                response = requests.get(url, params=params, timeout=10)
                response.raise_for_status()
                data = response.json()
                metadata["status"] = "SUCCESS"
                metadata["execution_duration_sec"] = round(time.time() - start_time, 4)
                return data, metadata
            except Exception as e:
                logger.warning(f"API extraction attempt {attempt} failed for '{url}': {e}")
                if attempt == self.max_retries:
                    metadata["error"] = str(e)
                    metadata["execution_duration_sec"] = round(time.time() - start_time, 4)
                    return [], metadata
                time.sleep(self.backoff_factor * (2 ** (attempt - 1)))
        
        return [], metadata
