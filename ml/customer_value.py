"""
Customer segmentation (RFM + K-Means) and customer lifetime value (BG/NBD + Gamma-Gamma).

Data: delivered orders per real customer (customer_unique_id) from the dbt marts,
observed through 2018-08-31 (the last full month of data).

1. RFM + K-Means. Recency, frequency and monetary value per customer, log-scaled and
   standardised; k chosen by silhouette score over k = 3..8; clusters named from their
   centroid profile.
2. BG/NBD + Gamma-Gamma (lifetimes). Validated out of time first: fit on orders up to
   2018-02-28, predict repeat purchases for the next 6 months and compare with what
   actually happened. Then refit on the full period and score 12-month expected value.

Results are written to DuckDB table ml_outputs.customer_segments and models/customer_value/.

Usage: PYTHONPATH=. python ml/customer_value.py
"""

import json
import os

import duckdb
import mlflow
import numpy as np
import pandas as pd
from lifetimes import BetaGeoFitter, GammaGammaFitter
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

DUCKDB_PATH = os.getenv("DUCKDB_PATH", "./data/commerceflow.duckdb")
OUT_DIR = "./models/customer_value"
TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db")
OBS_END = pd.Timestamp("2018-08-31")
CAL_END = pd.Timestamp("2018-02-28")
SEED = 42


def load_transactions() -> pd.DataFrame:
    with duckdb.connect(DUCKDB_PATH, read_only=True) as conn:
        return conn.execute("""
            SELECT customer_unique_id, order_purchase_at::date AS order_date,
                   total_payment_amount AS amount
            FROM main_marts.fact_orders
            WHERE order_status = 'delivered' AND total_payment_amount > 0
              AND order_purchase_at < ?::date + INTERVAL 1 DAY
            ORDER BY customer_unique_id, order_date, amount
        """, [OBS_END.date()]).df().assign(order_date=lambda d: pd.to_datetime(d.order_date))


def rfm_segments(tx: pd.DataFrame):
    rfm = tx.groupby("customer_unique_id").agg(
        last_order=("order_date", "max"), frequency=("order_date", "nunique"), monetary=("amount", "sum"))
    rfm["recency_days"] = (OBS_END - rfm.last_order).dt.days
    X = StandardScaler().fit_transform(np.log1p(rfm[["recency_days", "frequency", "monetary"]]))

    # silhouette on a fixed sample keeps model selection fast and reproducible
    rng = np.random.default_rng(SEED)
    idx = rng.choice(len(X), size=min(20000, len(X)), replace=False)
    scores = {}
    for k in range(3, 9):
        km = KMeans(n_clusters=k, n_init=10, random_state=SEED).fit(X)
        scores[k] = round(float(silhouette_score(X[idx], km.labels_[idx])), 4)
    best_k = max(scores, key=scores.get)
    km = KMeans(n_clusters=best_k, n_init=10, random_state=SEED).fit(X)
    rfm["cluster"] = km.labels_

    prof = rfm.groupby("cluster").agg(
        customers=("frequency", "size"), recency_days=("recency_days", "median"),
        repeat_share=("frequency", lambda f: (f > 1).mean()), avg_orders=("frequency", "mean"),
        median_spend=("monetary", "median"), total_spend=("monetary", "sum"))
    names = name_segments(prof)
    rfm["segment"] = rfm.cluster.map(names)
    prof["segment"] = prof.index.map(names)
    return rfm, prof, scores, best_k


def name_segments(prof: pd.DataFrame) -> dict:
    """Readable names from centroid profiles. Repeat buyers are named first; the rest are
    split by recency, and by value only when median spend really differs (>25%)."""
    names = {}
    one_timers = prof[prof.repeat_share <= 0.5]
    med_rec = one_timers.recency_days.median()
    spend_spread = one_timers.median_spend.max() / max(one_timers.median_spend.min(), 1e-9)
    for c, r in prof.iterrows():
        if r.repeat_share > 0.5:
            names[c] = "Repeat buyers"
            continue
        name = "Recent one-time buyers" if r.recency_days <= med_rec else "Lapsed one-time buyers"
        if spend_spread > 1.25:
            name += " (high spend)" if r.median_spend >= one_timers.median_spend.median() else " (low spend)"
        names[c] = name
    return names


def rfm_summary(tx: pd.DataFrame, end: pd.Timestamp) -> pd.DataFrame:
    """Per-customer BG/NBD inputs in days, computed directly (the lifetimes helper is
    incompatible with pandas 3). frequency = repeat purchase days, recency = first to
    last purchase, T = first purchase to `end`, monetary = mean value of repeat days."""
    daily = (tx[tx.order_date <= end]
             .groupby(["customer_unique_id", "order_date"], as_index=False)["amount"].sum()
             .sort_values(["customer_unique_id", "order_date"]))
    g = daily.groupby("customer_unique_id")
    first, last = g.order_date.min(), g.order_date.max()
    out = pd.DataFrame({
        "frequency": g.size() - 1,
        "recency": (last - first).dt.days.astype(float),
        "T": (end - first).dt.days.astype(float),
    })
    daily["is_repeat"] = g.cumcount() > 0
    out["monetary_value"] = (daily[daily.is_repeat].groupby("customer_unique_id").amount.mean()
                             .reindex(out.index).fillna(0.0))
    return out


def clv_models(tx: pd.DataFrame):
    # --- out-of-time validation of BG/NBD -----------------------------------------
    cal = rfm_summary(tx, CAL_END)
    holdout = tx[(tx.order_date > CAL_END) & (tx.order_date <= OBS_END)]
    cal["frequency_holdout"] = (holdout.groupby("customer_unique_id").order_date.nunique()
                                .reindex(cal.index).fillna(0))
    holdout_days = (OBS_END - CAL_END).days
    bgf_cal = BetaGeoFitter(penalizer_coef=0.001).fit(cal.frequency, cal.recency, cal["T"])
    cal["pred_holdout"] = bgf_cal.conditional_expected_number_of_purchases_up_to_time(
        holdout_days, cal.frequency, cal.recency, cal["T"])
    top = cal.pred_holdout >= cal.pred_holdout.quantile(0.9)
    validation = {
        "calibration_end": str(CAL_END.date()), "holdout_days": holdout_days,
        "customers_in_calibration": int(len(cal)),
        "actual_holdout_repeat_purchases": int(cal.frequency_holdout.sum()),
        "predicted_holdout_repeat_purchases": round(float(cal.pred_holdout.sum()), 1),
        "per_customer_mae": round(float((cal.pred_holdout - cal.frequency_holdout).abs().mean()), 4),
        # do the customers BG/NBD ranks highest actually come back more often?
        "holdout_return_rate_top_decile": round(float((cal[top].frequency_holdout > 0).mean()), 4),
        "holdout_return_rate_other_90pct": round(float((cal[~top].frequency_holdout > 0).mean()), 4),
    }

    # --- full-period fit for scoring -------------------------------------------------
    s = rfm_summary(tx, OBS_END)
    bgf = BetaGeoFitter(penalizer_coef=0.001).fit(s.frequency, s.recency, s["T"])
    s["p_alive"] = bgf.conditional_probability_alive(s.frequency, s.recency, s["T"])
    s["pred_purchases_365d"] = bgf.conditional_expected_number_of_purchases_up_to_time(
        365, s.frequency, s.recency, s["T"])

    rep = s[(s.frequency > 0) & (s.monetary_value > 0)]
    corr = float(np.corrcoef(rep.frequency, rep.monetary_value)[0, 1])
    # No penalizer: on this data any shrinkage pushes q below 1, where the model's
    # expected spend is undefined (and CLV goes negative). Guard against that.
    ggf = GammaGammaFitter(penalizer_coef=0.0).fit(rep.frequency, rep.monetary_value)
    p_, q_, v_ = (float(ggf.params_[k]) for k in ("p", "q", "v"))
    if q_ <= 1:
        raise RuntimeError(f"Gamma-Gamma fit is degenerate (q={q_:.3f} <= 1); expected spend undefined")
    implied_mean = p_ * v_ / (q_ - 1)
    s["expected_order_value"] = ggf.conditional_expected_average_profit(s.frequency, s.monetary_value)
    if (s["expected_order_value"] <= 0).any():
        raise RuntimeError("Gamma-Gamma produced non-positive expected order values")
    s["clv_12m"] = ggf.customer_lifetime_value(bgf, s.frequency, s.recency, s["T"], s.monetary_value,
                                               time=12, freq="D", discount_rate=0.01)
    validation["gamma_gamma_freq_monetary_corr"] = round(corr, 4)  # assumption: near 0
    validation["gamma_gamma_implied_mean_order_value"] = round(implied_mean, 2)
    validation["observed_mean_repeat_order_value"] = round(float(rep.monetary_value.mean()), 2)
    validation["repeat_customers_for_gamma_gamma"] = int(len(rep))
    return s, validation


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    tx = load_transactions()
    print(f"{len(tx):,} delivered orders from {tx.customer_unique_id.nunique():,} customers, through {OBS_END.date()}")

    rfm, prof, sil, k = rfm_segments(tx)
    print(f"\nK-Means silhouette by k: {sil}  -> k = {k}")
    print(prof.sort_values("total_spend", ascending=False).round(3).to_string())

    s, val = clv_models(tx)
    print("\nBG/NBD out-of-time validation:\n" + json.dumps(val, indent=2))

    out = rfm[["recency_days", "frequency", "monetary", "segment"]].join(
        s[["p_alive", "pred_purchases_365d", "expected_order_value", "clv_12m"]]).reset_index()
    out = out.round({"monetary": 2, "p_alive": 4, "pred_purchases_365d": 4,
                     "expected_order_value": 2, "clv_12m": 2})
    with duckdb.connect(DUCKDB_PATH) as conn:
        conn.execute("CREATE SCHEMA IF NOT EXISTS ml_outputs")
        conn.register("seg_df", out)
        conn.execute("CREATE OR REPLACE TABLE ml_outputs.customer_segments AS SELECT * FROM seg_df")

    summary = {"silhouette_by_k": sil, "k": k, "observation_end": str(OBS_END.date()),
               "segments": prof.reset_index().round(3).to_dict(orient="records"),
               "bgnbd_validation": val}
    with open(f"{OUT_DIR}/summary.json", "w") as f:
        json.dump(summary, f, indent=2, default=float)

    mlflow.set_tracking_uri(TRACKING_URI)
    mlflow.set_experiment("customer_value")
    with mlflow.start_run(run_name="rfm_kmeans_bgnbd"):
        mlflow.log_params({"k": k, "calibration_end": str(CAL_END.date()), "observation_end": str(OBS_END.date())})
        mlflow.log_metrics({"silhouette": sil[k], **{k_: v for k_, v in val.items() if isinstance(v, (int, float))}})
        mlflow.log_artifact(f"{OUT_DIR}/summary.json")
    print(f"\nWrote {len(out):,} rows to ml_outputs.customer_segments")


if __name__ == "__main__":
    main()
