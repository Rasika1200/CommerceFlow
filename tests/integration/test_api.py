"""API tests against the trained models and the built warehouse."""

import os

import duckdb
import pytest
from fastapi.testclient import TestClient

from commerceflow.config import load_config

CFG = load_config("configs/olist.yml")
pytestmark = pytest.mark.skipif(
    not (os.path.exists(f"{CFG.late_model_dir}/metadata.json") and os.path.exists(CFG.duckdb_path)),
    reason="models not trained; run ml/train_late_delivery.py and ml/customer_value.py",
)


@pytest.fixture(scope="module")
def client():
    from api.main import app
    return TestClient(app)


@pytest.fixture(scope="module")
def sample_ids():
    with duckdb.connect("./data/commerceflow.duckdb", read_only=True) as c:
        order = c.execute("SELECT order_id FROM main_ml.ml_order_features ORDER BY order_purchase_at DESC LIMIT 1").fetchone()[0]
        cust = c.execute("SELECT customer_unique_id FROM ml_outputs.customer_segments WHERE frequency > 1 LIMIT 1").fetchone()[0]
    return order, cust


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["late_delivery_model"]["status"] == "trained"


def test_predict_from_features(client):
    base = {"promised_days": 25, "promise_slack_days": 12, "total_price": 120.0, "total_freight": 15.0,
            "customer_state": "SP", "seller_state": "SP", "same_state": 1}
    r = client.post("/predict/late-delivery", json=base)
    assert r.status_code == 200
    body = r.json()
    assert 0 <= body["late_probability"] <= 1 and isinstance(body["high_risk"], bool)

    tight = {**base, "promised_days": 5, "promise_slack_days": -8}
    assert client.post("/predict/late-delivery", json=tight).json()["late_probability"] > body["late_probability"]


def test_validation_rejects_bad_input(client):
    assert client.post("/predict/late-delivery", json={"total_price": -1}).status_code == 422


def test_known_order_and_customer(client, sample_ids):
    order_id, cust_id = sample_ids
    r = client.get(f"/orders/{order_id}/late-risk")
    assert r.status_code == 200 and "actually_late" in r.json()
    c = client.get(f"/customers/{cust_id}")
    assert c.status_code == 200 and c.json()["segment"] == "Repeat buyers" and c.json()["clv_12m"] >= 0
    assert client.get("/customers/does-not-exist").status_code == 404
