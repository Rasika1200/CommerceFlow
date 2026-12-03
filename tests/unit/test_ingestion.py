"""
Unit tests for CommerceFlow Data Ingestion Engine.
"""

import pandas as pd

from ingestion.incremental import generate_idempotency_key
from ingestion.load import DataLoader
from ingestion.validate import DataValidator


def test_data_validator_valid_dataset(tmp_path):
    validator = DataValidator(quarantine_dir=str(tmp_path))
    df = pd.DataFrame([
        {"customer_id": "c1", "customer_unique_id": "u1", "zip_code_prefix": "12345", "city": "sao paulo", "state": "SP"},
        {"customer_id": "c2", "customer_unique_id": "u2", "zip_code_prefix": "54321", "city": "rio", "state": "RJ"}
    ])
    valid_df, quarentined_df, metrics = validator.validate(df, "customers")
    assert len(valid_df) == 2
    assert len(quarentined_df) == 0
    assert metrics["records_rejected"] == 0

def test_data_validator_quarantine_duplicates(tmp_path):
    validator = DataValidator(quarantine_dir=str(tmp_path))
    df = pd.DataFrame([
        {"customer_id": "c1", "customer_unique_id": "u1", "zip_code_prefix": "12345", "city": "sao paulo", "state": "SP"},
        {"customer_id": "c1", "customer_unique_id": "u1", "zip_code_prefix": "12345", "city": "sao paulo", "state": "SP"}
    ])
    valid_df, quarentined_df, metrics = validator.validate(df, "customers")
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
        {"seller_id": "s1", "zip_code_prefix": "10000", "city": "sp", "state": "SP"}
    ])
    result = loader.load_to_duckdb_raw(df, "sellers")
    assert result["records_loaded"] == 1


def test_validator_quarantines_null_pk_and_impossible_delivery(tmp_path):
    validator = DataValidator(quarantine_dir=str(tmp_path))
    df = pd.DataFrame([
        {"order_id": None, "customer_id": "c1", "order_status": "delivered",
         "purchased_at": "2017-01-01 10:00:00"},
        {"order_id": "o2", "customer_id": "c2", "order_status": "delivered",
         "purchased_at": "2017-06-01 10:00:00", "delivered_at": "2017-01-01 10:00:00"},
        {"order_id": "o3", "customer_id": "c3", "order_status": "delivered",
         "purchased_at": "2017-01-01 10:00:00", "delivered_at": "2017-01-05 10:00:00"},
    ])
    valid_df, quarantined_df, metrics = validator.validate(df, "orders")
    assert list(valid_df["order_id"]) == ["o3"]
    assert metrics["records_rejected"] == 2
    reasons = " ".join(quarantined_df["quarantine_reason"])
    assert "Null primary key" in reasons and "Delivery timestamp before purchase" in reasons


def test_validator_rejects_negative_prices(tmp_path):
    validator = DataValidator(quarantine_dir=str(tmp_path))
    df = pd.DataFrame([
        {"order_id": "o1", "order_item_id": 1, "product_id": "p1", "quantity": 1, "unit_price": -5.0, "freight_value": 1.0},
        {"order_id": "o1", "order_item_id": 2, "product_id": "p1", "quantity": 1, "unit_price": 10.0, "freight_value": 1.0},
        {"order_id": "o1", "order_item_id": 3, "product_id": "p1", "quantity": 0, "unit_price": 10.0, "freight_value": 1.0},
    ])
    valid_df, _, metrics = validator.validate(df, "order_items")
    assert len(valid_df) == 1 and metrics["records_rejected"] == 2
    assert metrics["rejection_reasons"] == {"Negative value in 'unit_price'": 1, "Non-positive value in 'quantity'": 1}


def test_order_status_must_use_contract_vocabulary(tmp_path):
    validator = DataValidator(quarantine_dir=str(tmp_path))
    df = pd.DataFrame([
        {"order_id": "o1", "customer_id": "c1", "order_status": "delivered", "purchased_at": "2020-01-01"},
        {"order_id": "o2", "customer_id": "c1", "order_status": "Fulfilled", "purchased_at": "2020-01-01"},
    ])
    valid_df, _, metrics = validator.validate(df, "orders")
    assert list(valid_df.order_id) == ["o1"] and metrics["records_rejected"] == 1


def test_reviews_use_composite_key(tmp_path):
    """Olist reuses review_id across orders; those rows are valid, true duplicates are not."""
    validator = DataValidator(quarantine_dir=str(tmp_path))
    df = pd.DataFrame([
        {"review_id": "r1", "order_id": "o1", "score": 5},
        {"review_id": "r1", "order_id": "o2", "score": 5},
        {"review_id": "r1", "order_id": "o2", "score": 5},
        {"review_id": "r2", "order_id": "o3", "score": 9},
    ])
    valid_df, _, metrics = validator.validate(df, "reviews")
    assert len(valid_df) == 2 and metrics["records_rejected"] == 2


def test_missing_required_column_quarantines_whole_batch(tmp_path):
    validator = DataValidator(quarantine_dir=str(tmp_path))
    df = pd.DataFrame([{"city": "sp"}])
    valid_df, quarantined_df, _ = validator.validate(df, "sellers")
    assert valid_df.empty and len(quarantined_df) == 1


def test_incremental_watermark_filters_old_rows(tmp_path):
    from ingestion.incremental import filter_incremental_data
    df = pd.DataFrame({"ts": ["2017-01-01 00:00:00", "2018-01-01 00:00:00"]})
    out = filter_incremental_data(df, "ts", "2017-06-01 00:00:00")
    assert len(out) == 1
