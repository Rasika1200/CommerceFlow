"""
Data Validation Engine for CommerceFlow.
Performs schema validation, duplicate detection, missing value profiling,
referential integrity checks, and quarantine routing for bad records.
"""

import os
from datetime import UTC, datetime
from typing import Any

import pandas as pd

from .logging_config import get_run_id, setup_logger

logger = setup_logger("commerceflow.validate")

# Define expected schemas for Olist tables
TABLE_SCHEMAS = {
    "olist_orders_dataset": {
        "required_columns": ["order_id", "customer_id", "order_status", "order_purchase_timestamp"],
        "primary_key": "order_id",
        "timestamp_cols": ["order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date", "order_delivered_customer_date", "order_estimated_delivery_date"]
    },
    "olist_order_items_dataset": {
        "required_columns": ["order_id", "order_item_id", "product_id", "seller_id", "price", "freight_value"],
        "primary_key": ["order_id", "order_item_id"],
        "numeric_cols": ["price", "freight_value"]
    },
    "olist_customers_dataset": {
        "required_columns": ["customer_id", "customer_unique_id", "customer_zip_code_prefix", "customer_city", "customer_state"],
        "primary_key": "customer_id"
    },
    "olist_products_dataset": {
        "required_columns": ["product_id", "product_category_name"],
        "primary_key": "product_id"
    },
    "olist_order_payments_dataset": {
        "required_columns": ["order_id", "payment_sequential", "payment_type", "payment_value"],
        "primary_key": ["order_id", "payment_sequential"],
        "numeric_cols": ["payment_value"]
    },
    "olist_order_reviews_dataset": {
        "required_columns": ["review_id", "order_id", "review_score"],
        # Olist reuses review_id across orders (827 cases), so the grain is review x order
        "primary_key": ["review_id", "order_id"],
        "numeric_cols": ["review_score"]
    },
    "olist_sellers_dataset": {
        "required_columns": ["seller_id", "seller_zip_code_prefix", "seller_city", "seller_state"],
        "primary_key": "seller_id"
    },
    "product_category_name_translation": {
        "required_columns": ["product_category_name", "product_category_name_english"],
        "primary_key": "product_category_name"
    }
}

class DataValidator:
    """Validates raw dataframes against business constraints and schema rules."""

    def __init__(self, quarantine_dir: str = "./data/quarantine"):
        self.quarantine_dir = quarantine_dir
        os.makedirs(self.quarantine_dir, exist_ok=True)

    def profile_dataframe(self, df: pd.DataFrame, table_name: str) -> dict[str, Any]:
        """Calculates statistical summary and null/duplicate metrics."""
        total_rows = len(df)
        if total_rows == 0:
            return {
                "table_name": table_name,
                "total_rows": 0,
                "null_counts": {},
                "duplicate_rows": 0,
                "null_percentage": 0.0
            }

        null_counts = df.isnull().sum().to_dict()
        total_cells = total_rows * len(df.columns)
        total_nulls = sum(null_counts.values())
        null_pct = round((total_nulls / total_cells) * 100, 2) if total_cells > 0 else 0.0
        dup_rows = df.duplicated().sum()

        return {
            "table_name": table_name,
            "total_rows": total_rows,
            "total_columns": len(df.columns),
            "null_counts": null_counts,
            "null_percentage": null_pct,
            "duplicate_rows": int(dup_rows),
            "duplicate_percentage": round((dup_rows / total_rows) * 100, 2)
        }

    def validate(self, df: pd.DataFrame, table_name: str) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
        """
        Validates a dataset according to schema requirements.
        Returns: (valid_df, quarantined_df, metrics_dict)
        """
        metrics = {
            "table_name": table_name,
            "records_read": len(df),
            "records_written": 0,
            "records_rejected": 0,
            "passed_checks": [],
            "failed_checks": []
        }

        if df.empty:
            metrics["passed_checks"].append("empty_dataset_check")
            return df, pd.DataFrame(), metrics

        schema = TABLE_SCHEMAS.get(table_name, {})
        required_cols = schema.get("required_columns", [])
        pk_cols = schema.get("primary_key")

        # 1. Column Presence Check
        missing_cols = [c for c in required_cols if c not in df.columns]
        if missing_cols:
            error_msg = f"Missing required columns for {table_name}: {missing_cols}"
            metrics["failed_checks"].append(error_msg)
            logger.error(error_msg)
            self._quarantine(df, table_name, "missing_schema_columns")
            return pd.DataFrame(), df, metrics

        metrics["passed_checks"].append("schema_column_check")

        valid_mask = pd.Series(True, index=df.index)
        rejection_reasons = pd.Series("", index=df.index)

        # 2. Primary Key Null Check
        if pk_cols:
            if isinstance(pk_cols, str):
                pk_cols = [pk_cols]
            for pk in pk_cols:
                pk_nulls = df[pk].isnull()
                if pk_nulls.any():
                    valid_mask &= ~pk_nulls
                    rejection_reasons[pk_nulls] += f"Null primary key '{pk}'; "

        # 3. Numeric & Non-Negative Validation
        numeric_cols = schema.get("numeric_cols", [])
        for num_col in numeric_cols:
            if num_col in df.columns:
                # check negative values for price/freight/payment_value
                neg_mask = (df[num_col] < 0)
                if neg_mask.any():
                    valid_mask &= ~neg_mask
                    rejection_reasons[neg_mask] += f"Negative value in '{num_col}'; "

        # 4. Timestamp Logic Check (order delivery >= order purchase)
        if table_name == "olist_orders_dataset":
            if "order_purchase_timestamp" in df.columns and "order_delivered_customer_date" in df.columns:
                p_dt = pd.to_datetime(df["order_purchase_timestamp"], errors="coerce")
                d_dt = pd.to_datetime(df["order_delivered_customer_date"], errors="coerce")
                invalid_dates = (d_dt.notnull()) & (d_dt < p_dt)
                if invalid_dates.any():
                    valid_mask &= ~invalid_dates
                    rejection_reasons[invalid_dates] += "Delivery timestamp before purchase timestamp; "

        # 5. Deduplication by PK
        if pk_cols:
            pk_dups = df.duplicated(subset=pk_cols, keep="first")
            if pk_dups.any():
                valid_mask &= ~pk_dups
                rejection_reasons[pk_dups] += f"Duplicate primary key {pk_cols}; "

        valid_df = df[valid_mask].copy()
        quarantined_df = df[~valid_mask].copy()

        if not quarantined_df.empty:
            quarantined_df["quarantine_reason"] = rejection_reasons[~valid_mask]
            quarantined_df["quarantine_timestamp"] = datetime.now(UTC).isoformat()
            quarantined_df["run_id"] = get_run_id()
            self._quarantine(quarantined_df, table_name, "data_rule_violations")
            metrics["failed_checks"].append(f"{len(quarantined_df)} records quarantined due to rule violations")
        else:
            metrics["passed_checks"].append("data_integrity_check")

        metrics["records_written"] = len(valid_df)
        metrics["records_rejected"] = len(quarantined_df)

        logger.info(
            f"Validated dataset '{table_name}'",
            extra={"metrics": metrics, "dataset": table_name}
        )

        return valid_df, quarantined_df, metrics

    def _quarantine(self, df: pd.DataFrame, table_name: str, reason: str):
        """Saves bad records to quarantine directory for auditing."""
        timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
        filename = f"{table_name}_quarantine_{reason}_{timestamp}.csv"
        path = os.path.join(self.quarantine_dir, filename)
        df.to_csv(path, index=False)
        logger.warning(f"Quarantined {len(df)} records for {table_name} at '{path}'")
