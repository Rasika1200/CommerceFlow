"""
Load the active store's validated raw layer (the data-contract tables) from DuckDB into
Snowflake.

For each of the 8 contract tables:
  1. export DuckDB raw.<table> (validated rows + _ingested_at/_run_id lineage) to Parquet
  2. PUT the file to an internal stage, @RAW.OLIST_STAGE/<table>/
  3. CREATE TABLE ... USING TEMPLATE from INFER_SCHEMA on the staged Parquet
  4. COPY INTO RAW.<TABLE> with MATCH_BY_COLUMN_NAME
  5. check the Snowflake row count equals the DuckDB row count

Auth is key-pair (no password). Connection settings come from the same environment
variables as the dbt profile: SNOWFLAKE_ACCOUNT, SNOWFLAKE_USER,
SNOWFLAKE_PRIVATE_KEY_PATH, SNOWFLAKE_ROLE, SNOWFLAKE_WAREHOUSE, SNOWFLAKE_DATABASE.

Usage:
    PYTHONPATH=. python scripts/load_to_snowflake.py            # load
    PYTHONPATH=. python scripts/load_to_snowflake.py --dry-run  # export + print SQL only
"""

import argparse
import os
import sys
import tempfile

import duckdb

from commerceflow.config import warehouse_path
from ingestion.run_ingestion import TABLES

STAGE, FILE_FORMAT = "RAW.OLIST_STAGE", "RAW.PARQUET_FMT"

SETUP_SQL = [
    "CREATE SCHEMA IF NOT EXISTS RAW",
    f"CREATE FILE FORMAT IF NOT EXISTS {FILE_FORMAT} TYPE = PARQUET USE_LOGICAL_TYPE = TRUE",
    f"CREATE STAGE IF NOT EXISTS {STAGE} FILE_FORMAT = {FILE_FORMAT}",
]


def table_sql(table: str, parquet_path: str) -> list[str]:
    target, loc = f"RAW.{table.upper()}", f"@{STAGE}/{table}/"
    return [
        f"PUT 'file://{parquet_path}' {loc} OVERWRITE = TRUE AUTO_COMPRESS = FALSE",
        # Upper-case the inferred names so unquoted identifiers in dbt resolve
        f"""CREATE OR REPLACE TABLE {target} USING TEMPLATE (
              SELECT ARRAY_AGG(OBJECT_CONSTRUCT(
                       'COLUMN_NAME', UPPER(COLUMN_NAME), 'TYPE', TYPE, 'NULLABLE', NULLABLE))
                     WITHIN GROUP (ORDER BY ORDER_ID)
              FROM TABLE(INFER_SCHEMA(LOCATION => '{loc}', FILE_FORMAT => '{FILE_FORMAT}')))""",
        f"""COPY INTO {target} FROM {loc}
              FILE_FORMAT = (FORMAT_NAME = '{FILE_FORMAT}')
              MATCH_BY_COLUMN_NAME = CASE_INSENSITIVE ON_ERROR = ABORT_STATEMENT""",
    ]


def connect():
    import snowflake.connector

    return snowflake.connector.connect(
        account=os.getenv("SNOWFLAKE_ACCOUNT", "RQLAACS-WM84042"),
        user=os.environ["SNOWFLAKE_USER"],
        private_key_file=os.path.expanduser(
            os.getenv("SNOWFLAKE_PRIVATE_KEY_PATH", "~/.snowflake/commerceflow_rsa_key.p8")),
        role=os.getenv("SNOWFLAKE_ROLE", "COMMERCEFLOW_ROLE"),
        warehouse=os.getenv("SNOWFLAKE_WAREHOUSE", "COMMERCEFLOW_WH"),
        database=os.getenv("SNOWFLAKE_DATABASE", "COMMERCEFLOW"),
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="export Parquet and print SQL, no Snowflake calls")
    args = ap.parse_args()

    workdir = tempfile.mkdtemp(prefix="cf_snowflake_")
    expected = {}
    with duckdb.connect(warehouse_path(), read_only=True) as duck:
        for t in TABLES:
            path = os.path.join(workdir, f"{t}.parquet")
            duck.execute(f"COPY raw.{t} TO '{path}' (FORMAT PARQUET)")
            expected[t] = duck.execute(f"SELECT count(*) FROM raw.{t}").fetchone()[0]

    if args.dry_run:
        for s in SETUP_SQL:
            print(s + ";")
        for t in TABLES:
            for s in table_sql(t, os.path.join(workdir, f"{t}.parquet")):
                print(s + ";")
        print(f"\n-- {len(TABLES)} tables exported to {workdir}: {expected}")
        return 0

    failed = []
    with connect() as conn, conn.cursor() as cur:
        for s in SETUP_SQL:
            cur.execute(s)
        for t in TABLES:
            for s in table_sql(t, os.path.join(workdir, f"{t}.parquet")):
                cur.execute(s)
            got = cur.execute(f"SELECT count(*) FROM RAW.{t.upper()}").fetchone()[0]
            ok = got == expected[t]
            print(f"  RAW.{t.upper():<38} {got:>8,} rows  {'ok' if ok else f'MISMATCH (DuckDB {expected[t]:,})'}")
            if not ok:
                failed.append(t)
    if failed:
        print(f"Row counts differ for: {failed}", file=sys.stderr)
        return 1
    print("All raw tables loaded into Snowflake and reconciled with DuckDB.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
