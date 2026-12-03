"""The Shopify adapter on a fixture in Shopify's real 71-column order-export format."""

import pytest

from ingestion.adapters import AdapterRunner
from ingestion.validate import DataValidator


@pytest.fixture(scope="module")
def frames():
    f, reports = AdapterRunner("adapters/shopify_orders_export.yml", "tests/fixtures/shopify").run()
    return f, {r.table: r for r in reports}


def test_orders_statuses_and_local_times(frames):
    f, _ = frames
    o = f["orders"].set_index("order_id")
    assert o.order_status.to_dict() == {"#1001": "delivered", "#1002": "delivered", "#1003": "processing",
                                        "#1004": "canceled", "#1005": "delivered"}
    assert str(o.loc["#1001", "purchased_at"]) == "2024-03-01 10:15:00"     # offset dropped, local time kept


def test_emails_hashed_and_normalised(frames):
    f, _ = frames
    o = f["orders"].set_index("order_id")
    assert o.loc["#1001", "customer_id"] == o.loc["#1003", "customer_id"]  # "Ann@Example.com" == "ann@example.com "
    assert not f["orders"].customer_id.str.contains("@").any()
    assert o.loc["#1005", "customer_id"] == "guest:#1005"


def test_lines_freight_and_payments(frames):
    f, _ = frames
    items = f["order_items"]
    assert len(items) == 6 and items.groupby("order_id").freight_value.sum()["#1001"] == 5.0
    assert set(items.seller_id) == {"Acme", "Leaf Co"}
    pay = f["payments"].set_index("order_id")
    assert "#1004" not in pay.index                      # refunded order: no payment
    assert pay.loc["#1002", "payment_type"] == "paypal express checkout"


def test_everything_passes_validation(frames, tmp_path):
    f, _ = frames
    v = DataValidator(quarantine_dir=str(tmp_path))
    assert all(v.validate(df, t)[2]["records_rejected"] == 0 for t, df in f.items())
