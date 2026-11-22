"""Shared feature definitions for training and serving the late-delivery model."""

import os

import duckdb
import pandas as pd

DUCKDB_PATH = os.getenv("DUCKDB_PATH", "./data/commerceflow.duckdb")

CATEGORICAL = ["customer_state", "seller_state", "main_category", "main_payment_type"]
NUMERIC = [
    "promised_days", "hours_to_shipping_limit", "approval_lag_hours",
    "purchase_dow", "purchase_hour", "same_state",
    "n_items", "n_sellers", "n_products", "total_price", "total_freight", "freight_ratio",
    "total_weight_g", "max_item_weight_g", "total_volume_cm3", "avg_photos",
    "max_installments", "n_payment_types",
    "seller_prior_delivered", "seller_prior_late_rate",
    "route_prior_delivered", "route_prior_late_rate",
    "seller_prior_avg_handling_days", "route_prior_avg_delivery_days", "promise_slack_days",
    "route_late_rate_30d", "network_late_rate_30d", "network_avg_delivery_days_30d",
]
FEATURES = NUMERIC + CATEGORICAL

# Compact set of features that describe the order, the promise and the operational
# history of its seller and route, without regime-specific identifiers (state names)
# or network-wide shock indicators that do not transfer across time periods.
ROBUST_NUMERIC = [
    "promise_slack_days", "promised_days", "route_prior_avg_delivery_days",
    "route_prior_late_rate", "route_late_rate_30d", "route_prior_delivered",
    "seller_prior_late_rate", "seller_prior_avg_handling_days", "seller_prior_delivered",
    "hours_to_shipping_limit", "approval_lag_hours", "same_state",
    "n_items", "n_sellers", "total_price", "total_freight", "freight_ratio",
    "total_weight_g", "total_volume_cm3", "purchase_dow",
]
TARGET = "is_late"


def load_order_features(path: str = DUCKDB_PATH) -> pd.DataFrame:
    with duckdb.connect(path, read_only=True) as conn:
        return conn.execute("SELECT * FROM main_ml.ml_order_features").df()


def prepare(df: pd.DataFrame, categories: dict | None = None) -> pd.DataFrame:
    """Cast columns to model dtypes. Pass the training `categories` when scoring so
    category codes line up; unseen values become missing."""
    X = df.reindex(columns=FEATURES).copy()
    for col in NUMERIC:
        X[col] = pd.to_numeric(X[col], errors="coerce").astype("float64")
    for col in CATEGORICAL:
        if categories is not None:
            X[col] = pd.Categorical(X[col], categories=categories[col])
        else:
            X[col] = X[col].astype("category")
    return X
