"""Adapter engine: mapping, type checks, derived and optional tables, contract errors."""

import pandas as pd
import pytest

from ingestion.adapters import AdapterError, AdapterRunner


def write(path, text):
    path.write_text(text)
    return str(path)


@pytest.fixture
def store(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "sales.csv").write_text(
        "invoice,cust,email,when,sku,qty,price\n"
        "A1,c1,ann@x.com,2024-01-05 10:00:00,P1,2,9.50\n"
        "A1,c1,ann@x.com,2024-01-05 10:00:00,P2,1,4.00\n"
        "A2,c2,bob@x.com,not-a-date,P1,1,9.50\n"
    )
    adapter = write(tmp_path / "a.yml", """
name: test
tables:
  orders:
    sql: |
      SELECT DISTINCT invoice AS order_id, cust AS customer_id, 'delivered' AS order_status,
             "when" AS purchased_at
      FROM src('sales.csv')
  order_items:
    sql: |
      SELECT invoice AS order_id, row_number() OVER (PARTITION BY invoice ORDER BY sku) AS order_item_id,
             sku AS product_id, qty AS quantity, price AS unit_price, pii_hash(email) AS extra_col
      FROM src('sales.csv')
""")
    return adapter, str(src)


def test_maps_derives_and_reports(store):
    frames, reports = AdapterRunner(*store).run()
    rep = {r.table: r for r in reports}
    assert len(frames["orders"]) == 2 and len(frames["order_items"]) == 3
    # type check: one purchase time is not a timestamp -> NULL, counted
    assert rep["orders"].cast_failures == {"purchased_at": 1}
    assert frames["orders"].purchased_at.isna().sum() == 1
    # unknown columns are dropped, omitted columns get contract defaults
    assert rep["order_items"].columns_dropped == ["extra_col"]
    assert set(frames["order_items"].seller_id) == {"store"}
    assert frames["order_items"].freight_value.eq(0).all()
    # derived tables
    assert rep["customers"].source == "derived" and len(frames["customers"]) == 2
    assert rep["products"].source == "derived" and set(frames["products"].product_id) == {"P1", "P2"}
    pay = frames["payments"].set_index("order_id").amount
    assert rep["payments"].source == "derived" and pay["A1"] == pytest.approx(23.0)
    # optional tables exist but are empty, with contract columns
    assert rep["reviews"].source == "empty" and list(frames["reviews"].columns)[:3] == ["review_id", "order_id", "score"]


def test_missing_required_column_is_a_clear_error(tmp_path, store):
    _, src = store
    adapter = write(tmp_path / "bad.yml", """
tables:
  orders:
    sql: SELECT invoice AS order_id FROM src('sales.csv')
  order_items:
    sql: SELECT invoice AS order_id FROM src('sales.csv')
""")
    with pytest.raises(AdapterError, match=r"'orders' is missing required columns \['customer_id'"):
        AdapterRunner(adapter, src).run()


def test_required_table_and_unknown_table(tmp_path, store):
    _, src = store
    with pytest.raises(AdapterError, match="required table 'order_items' is not mapped"):
        AdapterRunner(write(tmp_path / "a.yml", """
tables:
  orders:
    sql: SELECT 1 AS order_id, 1 AS customer_id, 'x' AS order_status, now() AS purchased_at
"""), src).run()
    with pytest.raises(AdapterError, match="not in the contract"):
        AdapterRunner(write(tmp_path / "b.yml", "tables:\n  invoices:\n    sql: SELECT 1\n"), src)


def test_pii_hash_never_returns_clear_text(tmp_path, store):
    _, src = store
    adapter = write(tmp_path / "pii.yml", """
tables:
  orders:
    sql: |
      SELECT DISTINCT invoice AS order_id, pii_hash(email) AS customer_id, 'delivered' AS order_status,
             '2024-01-01' AS purchased_at FROM src('sales.csv')
  order_items:
    sql: SELECT invoice AS order_id, 1 AS order_item_id, sku AS product_id, price AS unit_price FROM src('sales.csv')
""")
    frames, _ = AdapterRunner(adapter, src).run()
    ids = frames["orders"].customer_id
    assert not ids.str.contains("@").any() and ids.str.len().eq(64).all()
    assert isinstance(frames["orders"], pd.DataFrame)
