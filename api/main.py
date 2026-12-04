"""
CommerceFlow scoring API (FastAPI).

    GET  /health                          model + warehouse status
    POST /predict/late-delivery           score an order from its features
    GET  /orders/{order_id}/late-risk     score a known order from the feature mart
    GET  /customers/{customer_unique_id}  segment, probability active, 12-month CLV

Run: uvicorn api.main:app --reload   (docs at http://localhost:8000/docs)
"""

import json
import os
from functools import lru_cache

import duckdb
import pandas as pd
import xgboost as xgb
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from commerceflow.config import load_config, warehouse_path
from ml.features import prepare

CFG = load_config()
MODEL_DIR = os.getenv("LATE_MODEL_DIR", CFG.late_model_dir)

app = FastAPI(title="CommerceFlow scoring API", version="1.0.0",
              description=f"Late-delivery risk and customer value models for {CFG.name}.")


@lru_cache(maxsize=1)
def load_model():
    with open(f"{MODEL_DIR}/metadata.json") as f:
        meta = json.load(f)
    if meta.get("status") == "skipped":
        return None, meta
    if meta["kind"] == "xgb":
        model = xgb.XGBClassifier()
        model.load_model(f"{MODEL_DIR}/model.json")
    else:
        import joblib
        model = joblib.load(f"{MODEL_DIR}/model.joblib")
    return model, meta


def require_model():
    model, meta = load_model()
    if model is None:
        raise HTTPException(503, f"No late-delivery model for this store: {meta['reason']}")
    return model, meta


def score_frame(df: pd.DataFrame) -> list[float]:
    model, meta = require_model()
    X = prepare(df, meta["categories"])[meta["features"]]
    if meta["kind"] == "logreg":
        X = X.astype({c: "object" for c in meta.get("categorical", []) if c in X})
    return model.predict_proba(X)[:, 1].tolist()


def risk_response(p: float) -> dict:
    _, meta = load_model()
    return {
        "late_probability": round(p, 4),
        "high_risk": p >= meta["threshold_top10pct"],
        "high_risk_threshold": round(meta["threshold_top10pct"], 4),
        "model": meta["model_name"],
    }


def query(sql: str, params: list) -> pd.DataFrame:
    with duckdb.connect(warehouse_path(), read_only=True) as conn:
        return conn.execute(sql, params).df()


class OrderFeatures(BaseModel):
    """Features available when an order is approved. Unknown fields may be omitted
    (the model handles missing values); history fields come from the feature mart."""
    promised_days: float = Field(..., description="Days between purchase and the promised delivery date")
    promise_slack_days: float | None = Field(None, description="promised_days minus the route's historical average delivery time")
    route_prior_avg_delivery_days: float | None = None
    route_prior_late_rate: float | None = None
    route_late_rate_30d: float | None = None
    route_prior_delivered: float | None = None
    seller_prior_late_rate: float | None = None
    seller_prior_avg_handling_days: float | None = None
    seller_prior_delivered: float | None = None
    network_late_rate_30d: float | None = None
    network_avg_delivery_days_30d: float | None = None
    hours_to_shipping_limit: float | None = None
    approval_lag_hours: float | None = None
    purchase_dow: int | None = Field(None, ge=0, le=6)
    purchase_hour: int | None = Field(None, ge=0, le=23)
    same_state: int | None = Field(None, ge=0, le=1)
    n_items: int = Field(1, ge=1)
    n_sellers: int = Field(1, ge=1)
    n_products: int = Field(1, ge=1)
    total_price: float = Field(..., ge=0)
    total_freight: float = Field(..., ge=0)
    freight_ratio: float | None = None
    total_weight_g: float | None = None
    max_item_weight_g: float | None = None
    total_volume_cm3: float | None = None
    avg_photos: float | None = None
    max_installments: int | None = None
    n_payment_types: int | None = None
    customer_state: str | None = Field(None, examples=["SP"])
    seller_state: str | None = Field(None, examples=["SP"])
    main_category: str | None = Field(None, examples=["cama_mesa_banho"])
    main_payment_type: str | None = Field(None, examples=["credit_card"])


@app.get("/health")
def health():
    model, meta = load_model()
    late = ({"status": "trained", "model": meta["model_name"], "test_metrics": meta["test"][meta["model_name"]]}
            if model is not None else {"status": "skipped", "reason": meta["reason"]})
    return {"status": "ok", "store": CFG.name, "late_delivery_model": late,
            "warehouse": os.path.exists(warehouse_path())}


@app.post("/predict/late-delivery")
def predict_late_delivery(order: OrderFeatures):
    row = order.model_dump()
    if row["freight_ratio"] is None and row["total_price"] > 0:
        row["freight_ratio"] = row["total_freight"] / row["total_price"]
    return risk_response(score_frame(pd.DataFrame([row]))[0])


@app.get("/orders/{order_id}/late-risk")
def order_late_risk(order_id: str):
    df = query("SELECT * FROM main_ml.ml_order_features WHERE order_id = ?", [order_id])
    if df.empty:
        raise HTTPException(404, f"order {order_id} not found in feature mart")
    out = risk_response(score_frame(df)[0])
    out.update(order_id=order_id, actually_late=bool(df.is_late.iloc[0]))
    return out


def _num(v):
    """CLV columns are NULL when a store's data cannot support CLV."""
    return None if pd.isna(v) else float(v)


@app.get("/customers/{customer_unique_id}")
def customer_value(customer_unique_id: str):
    df = query("SELECT * FROM ml_outputs.customer_segments WHERE customer_unique_id = ?", [customer_unique_id])
    if df.empty:
        raise HTTPException(404, f"customer {customer_unique_id} not found")
    r = df.iloc[0]
    return {
        "customer_unique_id": customer_unique_id, "segment": r.segment,
        "orders": int(r.frequency), "total_spend": float(r.monetary), "recency_days": int(r.recency_days),
        "probability_active": _num(r.p_alive), "expected_purchases_next_12m": _num(r.pred_purchases_365d),
        "clv_12m": _num(r.clv_12m),
    }
