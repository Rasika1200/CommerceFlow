"""
Adapter engine: map a store's export files onto the CommerceFlow data contract.

An adapter (adapters/*.yml) holds one DuckDB SELECT per contract table. In the SQL:
  src('file.csv')     reads a CSV from the store's source folder, every column as text
  src_parquet('f')    reads a Parquet file from the source folder
  pii_hash(x)         salted SHA-256 of a value (salt from COMMERCEFLOW_PII_SALT), for
                      emails or names that must not reach the warehouse in clear text

For each contract table the engine:
  1. runs the adapter's SELECT (or builds the table from others when it is "derived"
     and the adapter leaves it out, or creates it empty when it is "optional"),
  2. checks required columns are present and drops columns the contract does not know,
  3. casts every column to its contract type with TRY_CAST and counts values that do
     not convert, fills omitted columns with their default or NULL,
  4. returns pandas DataFrames plus a mapping report for the data-quality report.
"""

import os
import re
from dataclasses import dataclass, field

import duckdb
import pandas as pd
import yaml

_REPO_CONTRACT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "contract", "contract.yml")
# Fall back to the working directory when the package is installed into site-packages
CONTRACT_PATH = _REPO_CONTRACT if os.path.exists(_REPO_CONTRACT) else os.path.join("contract", "contract.yml")
DUCK_TYPES = {"varchar": "VARCHAR", "integer": "BIGINT", "double": "DOUBLE", "timestamp": "TIMESTAMP"}

# How a derived table is built when the adapter does not provide it
DERIVATIONS = {
    "customers": "SELECT DISTINCT customer_id, customer_id AS customer_unique_id FROM c_orders",
    "products": "SELECT DISTINCT product_id FROM c_order_items",
    "sellers": "SELECT DISTINCT seller_id FROM c_order_items",
    "payments": """
        SELECT order_id, 1 AS payment_sequential, 'not_defined' AS payment_type, 1 AS installments,
               round(sum(quantity * unit_price + coalesce(freight_value, 0)), 2) AS amount
        FROM c_order_items
        WHERE quantity > 0 AND unit_price >= 0      -- only lines that pass validation are sales
        GROUP BY order_id""",
}


class AdapterError(ValueError):
    """The adapter does not satisfy the contract (missing required table or column)."""


@dataclass
class TableReport:
    table: str
    source: str                       # mapped | derived | empty
    rows: int = 0
    columns_mapped: list = field(default_factory=list)
    columns_defaulted: list = field(default_factory=list)
    columns_dropped: list = field(default_factory=list)
    cast_failures: dict = field(default_factory=dict)   # column -> values that did not convert


def load_contract(path: str = CONTRACT_PATH) -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def contract_tables(contract: dict | None = None) -> list[str]:
    return list((contract or load_contract())["tables"])


def load_adapter(path: str) -> dict:
    with open(path) as f:
        adapter = yaml.safe_load(f)
    if not isinstance(adapter, dict) or "tables" not in adapter:
        raise AdapterError(f"{path}: an adapter needs a top-level 'tables:' mapping")
    return adapter


def _expand(sql: str, source_dir: str) -> str:
    def path(name):
        p = os.path.join(source_dir, name)
        if not os.path.exists(p):
            raise AdapterError(f"source file not found: {p}")
        return p.replace("'", "''")

    sql = re.sub(r"src\(\s*'([^']+)'\s*\)",
                 lambda m: f"read_csv('{path(m.group(1))}', header=true, all_varchar=true)", sql)
    return re.sub(r"src_parquet\(\s*'([^']+)'\s*\)", lambda m: f"read_parquet('{path(m.group(1))}')", sql)


def _literal(value, ctype: str) -> str:
    if value is None:
        return f"NULL::{DUCK_TYPES[ctype]}"
    if isinstance(value, str):
        return "'" + value.replace("'", "''") + "'"
    return f"{value}::{DUCK_TYPES[ctype]}"


class AdapterRunner:
    def __init__(self, adapter_path: str, source_dir: str, contract: dict | None = None):
        self.adapter_path = adapter_path
        self.adapter = load_adapter(adapter_path)
        self.source_dir = source_dir
        self.contract = contract or load_contract()
        unknown = set(self.adapter["tables"]) - set(self.contract["tables"])
        if unknown:
            raise AdapterError(f"{adapter_path}: tables not in the contract: {sorted(unknown)}")

    def run(self) -> tuple[dict[str, pd.DataFrame], list[TableReport]]:
        con = duckdb.connect()
        salt = os.getenv("COMMERCEFLOW_PII_SALT", "commerceflow")
        con.execute(f"CREATE MACRO pii_hash(x) AS CASE WHEN x IS NULL THEN NULL "
                    f"ELSE sha256('{salt}' || CAST(x AS VARCHAR)) END")
        frames, reports = {}, []
        for table, spec in self.contract["tables"].items():
            report = self._build(con, table, spec)
            frames[table] = con.execute(f"SELECT * FROM c_{table}").df()
            report.rows = len(frames[table])
            reports.append(report)
        con.close()
        return frames, reports

    def _build(self, con, table: str, spec: dict) -> TableReport:
        cols = spec["columns"]
        mapping = self.adapter["tables"].get(table)
        if mapping:
            sql = _expand(mapping["sql"], self.source_dir)
            source = "mapped"
        elif spec["presence"] == "derived":
            sql, source = DERIVATIONS[table], "derived"
        elif spec["presence"] == "optional":
            sql, source = None, "empty"
        else:
            raise AdapterError(f"{self.adapter_path}: required table '{table}' is not mapped")

        report = TableReport(table=table, source=source)
        if sql is None:
            select = ", ".join(f"NULL::{DUCK_TYPES[c['type']]} AS {name}" for name, c in cols.items())
            con.execute(f"CREATE TABLE c_{table} AS SELECT {select} LIMIT 0")
            return report

        try:
            con.execute(f"CREATE TEMP VIEW src_{table} AS {sql}")
            present = [r[0] for r in con.execute(f"DESCRIBE src_{table}").fetchall()]
        except duckdb.Error as e:
            raise AdapterError(f"{self.adapter_path}: SQL for '{table}' failed: {e}") from e

        missing = [n for n, c in cols.items() if c.get("required") and n not in present]
        if missing:
            raise AdapterError(f"{self.adapter_path}: '{table}' is missing required columns {missing}")
        report.columns_dropped = [c for c in present if c not in cols]

        select, checks = [], []
        for name, c in cols.items():
            dtype = DUCK_TYPES[c["type"]]
            if name in present:
                report.columns_mapped.append(name)
                expr = f"TRY_CAST(trim(CAST({name} AS VARCHAR)) AS {dtype})"
                select.append(f"{expr} AS {name}")
                checks.append(f"count(*) FILTER (WHERE {name} IS NOT NULL "
                              f"AND trim(CAST({name} AS VARCHAR)) <> '' AND {expr} IS NULL) AS {name}")
            else:
                report.columns_defaulted.append(name)
                select.append(f"{_literal(c.get('default'), c['type'])} AS {name}")
        con.execute(f"CREATE TABLE c_{table} AS SELECT {', '.join(select)} FROM src_{table}")
        if checks:
            row = con.execute(f"SELECT {', '.join(checks)} FROM src_{table}").fetchone()
            names = [n for n in cols if n in present]
            report.cast_failures = {n: int(v) for n, v in zip(names, row, strict=True) if v}
        return report
