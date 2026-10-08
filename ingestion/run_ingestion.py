"""
Standalone Ingestion Script for CommerceFlow.
Extracts raw files, validates them, and populates DuckDB 'raw' schema and S3 lake format.
"""

import os
from ingestion.extract import DataExtractor
from ingestion.load import DataLoader
from ingestion.logging_config import setup_logger

logger = setup_logger("commerceflow.run_ingestion")

TABLES = [
    "olist_orders_dataset",
    "olist_order_items_dataset",
    "olist_customers_dataset",
    "olist_products_dataset",
    "olist_order_payments_dataset",
    "olist_order_reviews_dataset",
    "olist_sellers_dataset",
    "product_category_name_translation"
]

def run_full_ingestion(is_incremental: bool = False):
    extractor = DataExtractor()
    loader = DataLoader()
    results = {}

    for table in TABLES:
        logger.info(f"Processing ingestion for table '{table}'...")
        df, metadata = extractor.extract_table(table, is_incremental=is_incremental)
        if not df.empty:
            lake_meta = loader.load_to_s3_datalake(df, table)
            dw_meta = loader.load_to_duckdb_raw(df, table)
            results[table] = {
                "records": len(df),
                "high_watermark": metadata.get("high_watermark"),
                "lake_manifest": lake_meta.get("s3_key")
            }
        else:
            logger.warning(f"No records extracted for '{table}'")

    logger.info("Ingestion completed successfully", extra={"metrics": results})
    return results

if __name__ == "__main__":
    run_full_ingestion()
