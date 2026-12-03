"""
Ingestion for the active store (see commerceflow/config.py):

  adapter (store exports -> data contract) -> validation and quarantine
  -> Parquet data lake + DuckDB raw schema -> data-quality report

Usage: PYTHONPATH=. python ingestion/run_ingestion.py
"""

import os

import duckdb

from commerceflow.config import load_config, warehouse_path
from commerceflow.quality import write_quality_report
from ingestion.adapters import AdapterRunner, contract_tables
from ingestion.load import DataLoader
from ingestion.logging_config import setup_logger
from ingestion.validate import DataValidator

logger = setup_logger("commerceflow.run_ingestion")

TABLES = contract_tables()


def _drop_stale_raw_tables(path: str) -> None:
    """Remove raw tables that are not in the contract (e.g. from an older layout)."""
    with duckdb.connect(path) as conn:
        conn.execute("CREATE SCHEMA IF NOT EXISTS raw")
        existing = [r[0] for r in conn.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema = 'raw'").fetchall()]
        for t in existing:
            if t not in TABLES:
                conn.execute(f'DROP TABLE raw."{t}"')
                logger.info(f"Dropped stale raw table raw.{t}")


def run_full_ingestion(is_incremental: bool = False) -> dict:
    cfg = load_config()
    path = warehouse_path()
    logger.info(f"Ingesting store '{cfg.name}' with adapter {cfg.adapter} from {cfg.source_dir}")
    frames, mapping_reports = AdapterRunner(cfg.adapter, cfg.source_dir).run()

    _drop_stale_raw_tables(path)
    validator = DataValidator(quarantine_dir=os.path.join(cfg.artifacts_dir, "quarantine"))
    loader = DataLoader(duckdb_path=path)
    results, validation = {}, {}
    for table in TABLES:
        valid_df, _, metrics = validator.validate(frames[table], table)
        validation[table] = metrics
        # Load even when empty so every contract table exists downstream
        lake = loader.load_to_datalake(valid_df, table) if not valid_df.empty else {}
        loader.load_to_duckdb_raw(valid_df if not valid_df.empty else frames[table].head(0), table,
                                  allow_empty=True)
        results[table] = {"records": len(valid_df), "lake_partition": lake.get("partition_path")}

    stats = {t: {"non_null_share": {c: round(float(f[c].notna().mean()), 4) if len(f) else 0.0
                                      for c in f.columns}} for t, f in frames.items()}
    write_quality_report(cfg, mapping_reports, validation, stats)
    logger.info("Ingestion completed successfully", extra={"metrics": results})
    return results


if __name__ == "__main__":
    run_full_ingestion()
