"""
Unit tests for CommerceFlow Data Ingestion Engine.
"""

import os
import pytest
import pandas as pd
from ingestion.extract import DataExtractor
from ingestion.validate import DataValidator
from ingestion.load import DataLoader
from ingestion.incremental import WatermarkManager, generate_idempotency_key

def test_data_validator_valid_dataset():
    validator = DataValidator(quarantine_dir="./data/test_quarantine")
    df = pd.DataFrame([
        {"customer_id": "c1", "customer_unique_id": "u1", "customer_zip_code_prefix": 12345, "customer_city": "sao paulo", "customer_state": "SP"},
        {"customer_id": "c2", "customer_unique_id": "u2", "customer_zip_code_prefix": 54321, "customer_city": "rio", "customer_state": "RJ"}
    ])
    valid_df, quarentined_df, metrics = validator.validate(df, "olist_customers_dataset")
    assert len(valid_df) == 2
    assert len(quarentined_df) == 0
    assert metrics["records_rejected"] == 0

def test_data_validator_quarantine_duplicates():
    validator = DataValidator(quarantine_dir="./data/test_quarantine")
    df = pd.DataFrame([
        {"customer_id": "c1", "customer_unique_id": "u1", "customer_zip_code_prefix": 12345, "customer_city": "sao paulo", "customer_state": "SP"},
        {"customer_id": "c1", "customer_unique_id": "u1", "customer_zip_code_prefix": 12345, "customer_city": "sao paulo", "customer_state": "SP"}
    ])
    valid_df, quarentined_df, metrics = validator.validate(df, "olist_customers_dataset")
    assert len(valid_df) == 1
    assert len(quarentined_df) == 1
    assert metrics["records_rejected"] == 1

def test_idempotency_key_generation():
    row = pd.Series({"order_id": "ord_100", "order_item_id": 1})
    key1 = generate_idempotency_key(row, ["order_id", "order_item_id"])
    key2 = generate_idempotency_key(row, ["order_id", "order_item_id"])
    assert key1 == key2
    assert len(key1) == 64  # SHA256 hex length

def test_data_extraction_and_loading(tmp_path):
    # Test loading into DuckDB raw
    loader = DataLoader(duckdb_path=str(tmp_path / "test.duckdb"))
    df = pd.DataFrame([
        {"seller_id": "s1", "seller_zip_code_prefix": 10000, "seller_city": "sp", "seller_state": "SP"}
    ])
    result = loader.load_to_duckdb_raw(df, "olist_sellers_dataset")
    assert result["records_loaded"] == 1
