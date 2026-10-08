"""
Incremental Watermark and Idempotency Management Engine for CommerceFlow.
Manages ingestion watermarks, change data capturing (CDC), and idempotency hashing.
"""

import os
import json
import hashlib
from typing import Dict, Any, Optional
import pandas as pd
from datetime import datetime, timezone
from .logging_config import setup_logger

logger = setup_logger("commerceflow.incremental")

class WatermarkManager:
    """Persists and retrieves ingestion watermarks for incremental data extraction."""

    def __init__(self, watermark_file: str = "./data/processed/watermarks.json"):
        self.watermark_file = watermark_file
        os.makedirs(os.path.dirname(self.watermark_file), exist_ok=True)
        self.watermarks = self._load_watermarks()

    def _load_watermarks(self) -> Dict[str, Any]:
        if os.path.exists(self.watermark_file):
            try:
                with open(self.watermark_file, "r") as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"Could not read watermark file at '{self.watermark_file}': {e}")
                return {}
        return {}

    def get_watermark(self, table_name: str) -> Optional[str]:
        """Gets the high watermark (last processed timestamp string) for a table."""
        return self.watermarks.get(table_name, {}).get("high_watermark")

    def update_watermark(self, table_name: str, high_watermark: str, record_count: int = 0):
        """Updates and persists the high watermark for a table."""
        self.watermarks[table_name] = {
            "high_watermark": str(high_watermark),
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "last_record_count": record_count
        }
        with open(self.watermark_file, "w") as f:
            json.dump(self.watermarks, f, indent=2)
        logger.info(f"Updated watermark for {table_name} to '{high_watermark}'")

def generate_idempotency_key(row: pd.Series, pk_cols: list) -> str:
    """Generates a deterministic SHA256 idempotency key for a row."""
    pk_str = "_".join([str(row[c]) for c in pk_cols if c in row])
    return hashlib.sha256(pk_str.encode("utf-8")).hexdigest()

def filter_incremental_data(
    df: pd.DataFrame,
    timestamp_col: str,
    last_watermark: Optional[str]
) -> pd.DataFrame:
    """Filters dataframe to return only records newer than last_watermark."""
    if df.empty or not last_watermark or timestamp_col not in df.columns:
        return df

    # Convert timestamps for comparison
    ts_series = pd.to_datetime(df[timestamp_col], errors="coerce")
    wm_dt = pd.to_datetime(last_watermark)
    
    filtered_df = df[ts_series > wm_dt].copy()
    logger.info(
        f"Incremental filter on column '{timestamp_col}' (Watermark: {last_watermark}): "
        f"{len(df)} total -> {len(filtered_df)} new records"
    )
    return filtered_df
