"""
Data Validation Engine for CommerceFlow.
Performs schema validation, duplicate detection, missing value profiling,
referential integrity checks, and quarantine routing for bad records.
"""

import os
from datetime import UTC, datetime
from typing import Any

import pandas as pd

from .adapters import load_contract
from .logging_config import get_run_id, setup_logger

logger = setup_logger("commerceflow.validate")

_CONTRACT = load_contract()

# Built from the data contract: required columns and primary keys per canonical table.
TABLE_SCHEMAS = {
    name: {
        "required_columns": [c for c, spec in t["columns"].items() if spec.get("required")],
        "primary_key": t["primary_key"],
    }
    for name, t in _CONTRACT["tables"].items()
}
# Business rules on top of the contract
TABLE_SCHEMAS["order_items"]["numeric_cols"] = ["unit_price", "freight_value"]
TABLE_SCHEMAS["order_items"]["positive_cols"] = ["quantity"]
TABLE_SCHEMAS["payments"]["numeric_cols"] = ["amount"]
TABLE_SCHEMAS["reviews"]["range_cols"] = {"score": (1, 5)}
TABLE_SCHEMAS["orders"]["allowed_values"] = {"order_status": set(_CONTRACT["order_status_values"])}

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

        for col in schema.get("positive_cols", []):
            if col in df.columns:
                bad = df[col].notna() & (df[col] <= 0)
                if bad.any():
                    valid_mask &= ~bad
                    rejection_reasons[bad] += f"Non-positive value in '{col}'; "

        for col, (lo, hi) in schema.get("range_cols", {}).items():
            if col in df.columns:
                bad = df[col].notna() & ~df[col].between(lo, hi)
                if bad.any():
                    valid_mask &= ~bad
                    rejection_reasons[bad] += f"'{col}' outside {lo}-{hi}; "

        for col, allowed in schema.get("allowed_values", {}).items():
            if col in df.columns:
                bad = ~df[col].isin(allowed)
                if bad.any():
                    valid_mask &= ~bad
                    rejection_reasons[bad] += f"'{col}' not in the contract vocabulary; "

        # 4. Timestamp Logic Check (order delivery >= order purchase)
        if table_name == "orders":
            if "purchased_at" in df.columns and "delivered_at" in df.columns:
                p_dt = pd.to_datetime(df["purchased_at"], errors="coerce")
                d_dt = pd.to_datetime(df["delivered_at"], errors="coerce")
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

        reasons = {}
        for text in rejection_reasons[~valid_mask]:
            for reason in filter(None, (r.strip() for r in text.split(";"))):
                reasons[reason] = reasons.get(reason, 0) + 1
        metrics["rejection_reasons"] = reasons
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
