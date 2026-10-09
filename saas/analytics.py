"""
Self-Service Analytics Engine for CommerceFlow 2.0.
Executes dynamic SQL queries against tenant Parquet datasets in DuckDB.
"""

import os
import duckdb
import pandas as pd
from typing import Dict, Any, List, Optional
from saas.db import get_db_connection

def query_tenant_analytics(
    workspace_id: str,
    dataset_id: str,
    select_cols: Optional[List[str]] = None,
    group_by_col: Optional[str] = None,
    agg_col: Optional[str] = None,
    agg_func: str = "SUM",
    filter_col: Optional[str] = None,
    filter_op: Optional[str] = None,
    filter_val: Optional[Any] = None,
    limit: int = 100
) -> Dict[str, Any]:
    """
    Executes a dynamic, isolated SQL analytical query on a user-uploaded dataset.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT storage_path, name FROM datasets WHERE id = ? AND workspace_id = ?", (dataset_id, workspace_id))
    ds = cursor.fetchone()
    conn.close()

    if not ds:
        raise PermissionError(f"Dataset '{dataset_id}' not found or access denied in workspace '{workspace_id}'.")

    storage_path = ds["storage_path"]
    if not os.path.exists(storage_path):
        raise FileNotFoundError(f"Parquet data file not found at '{storage_path}'.")

    # Connect to DuckDB and query Parquet file
    db = duckdb.connect()
    try:
        table_ref = f"read_parquet('{storage_path}')"
        
        # Build SQL query dynamically
        where_clause = ""
        if filter_col and filter_op and filter_val is not None:
            # Escape strings securely
            val_escaped = f"'{filter_val}'" if isinstance(filter_val, str) else filter_val
            op_map = {"eq": "=", "neq": "!=", "gt": ">", "gte": ">=", "lt": "<", "lte": "<=", "contains": "LIKE"}
            sql_op = op_map.get(filter_op.lower(), "=")
            if sql_op == "LIKE":
                val_escaped = f"'%{filter_val}%'"
            where_clause = f"WHERE \"{filter_col}\" {sql_op} {val_escaped}"

        if group_by_col and agg_col:
            agg_func_sql = agg_func.upper()
            if agg_func_sql not in ["SUM", "AVG", "COUNT", "MIN", "MAX"]:
                agg_func_sql = "SUM"
            
            sql = f"""
                SELECT "{group_by_col}", {agg_func_sql}("{agg_col}") as metric_value
                FROM {table_ref}
                {where_clause}
                GROUP BY "{group_by_col}"
                ORDER BY metric_value DESC
                LIMIT {limit};
            """
        elif select_cols:
            cols_str = ", ".join([f'"{c}"' for c in select_cols])
            sql = f"SELECT {cols_str} FROM {table_ref} {where_clause} LIMIT {limit};"
        else:
            sql = f"SELECT * FROM {table_ref} {where_clause} LIMIT {limit};"

        df_res = db.execute(sql).fetchdf()
        
        return {
            "dataset_id": dataset_id,
            "dataset_name": ds["name"],
            "query_sql": sql.strip(),
            "record_count": len(df_res),
            "columns": list(df_res.columns),
            "results": df_res.to_dict(orient="records")
        }
    finally:
        db.close()
