"""
Customer segmentation (RFM + K-Means) and customer lifetime value (BG/NBD + Gamma-Gamma).

Data: delivered orders per real customer (customer_unique_id) from the dbt marts, observed
through the end of the month of the last order. The CLV check calibrates on everything up
to six months earlier and predicts those last six months.

1. RFM + K-Means. Recency, frequency and monetary value per customer, log-scaled and
   standardised; k chosen by silhouette score over k = 3..8; clusters named from their
   centroid profile.
2. BG/NBD + Gamma-Gamma (lifetimes). Validated out of time first (calibrate, then predict
   the next six months and compare with what happened), then refit on the full period and
   score 12-month expected value. CLV is only produced when there are enough repeat
   customers and the fitted model is well-defined; otherwise segments are still written
   and the summary records why CLV was skipped.

Results go to DuckDB table ml_outputs.customer_segments and the store's artifacts folder.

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

from commerceflow.config import load_config, warehouse_path

TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db")
SEED = 42
MIN_CUSTOMERS_FOR_SEGMENTS = 100
MIN_REPEAT_CUSTOMERS_FOR_CLV = 100


class ClvSkipped(Exception):
    """The data cannot support a trustworthy CLV model; the message says why."""


def observation_window(path: str) -> tuple[pd.Timestamp, pd.Timestamp]:
    """Observation end: the end of the month of the last completed order, but never past
    the last day the data covers. Calibration end: six months earlier (month end)."""
    with duckdb.connect(path, read_only=True) as conn:
        last, data_end = conn.execute(
            "SELECT max(order_purchase_at) FILTER (WHERE order_status = 'delivered'), max(order_purchase_at) "
            "FROM main_marts.fact_orders").fetchone()
    if last is None:
        raise SystemExit("No delivered orders in fact_orders; nothing to segment.")
    obs_end = min(pd.Timestamp(last).normalize() + pd.offsets.MonthEnd(0), pd.Timestamp(data_end).normalize())
    return obs_end, obs_end - pd.DateOffset(months=6) + pd.offsets.MonthEnd(0)


def load_transactions(path: str, obs_end: pd.Timestamp) -> pd.DataFrame:
    with duckdb.connect(path, read_only=True) as conn:
        return conn.execute("""
            SELECT customer_unique_id, order_purchase_at::date AS order_date,
                   total_payment_amount AS amount
            FROM main_marts.fact_orders
            WHERE order_status = 'delivered' AND total_payment_amount > 0
              AND order_purchase_at < ?::date + INTERVAL 1 DAY
            ORDER BY customer_unique_id, order_date, amount
        """, [obs_end.date()]).df().assign(order_date=lambda d: pd.to_datetime(d.order_date))


def rfm_segments(tx: pd.DataFrame, obs_end: pd.Timestamp):
    rfm = tx.groupby("customer_unique_id").agg(
        last_order=("order_date", "max"), frequency=("order_date", "nunique"), monetary=("amount", "sum"))
    rfm["recency_days"] = (obs_end - rfm.last_order).dt.days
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
    """Readable, unique names from cluster profiles. Each cluster starts as "Repeat buyers"
    or "One-time buyers"; when several clusters share a name they are told apart by
    recency ("Recent"/"Lapsed"), then by spend ("high"/"low spend") if still tied."""
    names = {c: "Repeat buyers" if r.repeat_share > 0.5 else "One-time buyers" for c, r in prof.iterrows()}

    def split(group_ids, label_fn):
        sub_prof = prof.loc[group_ids]
        for c in group_ids:
            names[c] = label_fn(c, sub_prof)

    for base in set(names.values()):
        ids = [c for c, n in names.items() if n == base]
        if len(ids) < 2:
            continue
        lower = base[0].lower() + base[1:]
        split(ids, lambda c, sp, lower=lower: ("Recent " if prof.loc[c, "recency_days"] <= sp.recency_days.median()
                                               else "Lapsed ") + lower)
        for name in set(names[c] for c in ids):
            tied = [c for c in ids if names[c] == name]
            if len(tied) > 1:
                med = prof.loc[tied, "median_spend"].median()
                for c in tied:
                    names[c] = f"{name} ({'high' if prof.loc[c, 'median_spend'] >= med else 'low'} spend)"
    seen = {}
    for c in sorted(names, key=lambda c: -prof.loc[c, "total_spend"]):   # last resort: number duplicates
        seen[names[c]] = seen.get(names[c], 0) + 1
        if seen[names[c]] > 1:
            names[c] = f"{names[c]} {seen[names[c]]}"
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


def clv_models(tx: pd.DataFrame, obs_end: pd.Timestamp, cal_end: pd.Timestamp):
    OBS_END, CAL_END = obs_end, cal_end
    # --- out-of-time validation of BG/NBD -----------------------------------------
    cal = rfm_summary(tx, CAL_END)
    if int((cal.frequency > 0).sum()) < MIN_REPEAT_CUSTOMERS_FOR_CLV:
        raise ClvSkipped(f"only {int((cal.frequency > 0).sum())} customers had repeat purchases before "
                         f"{CAL_END.date()}; at least {MIN_REPEAT_CUSTOMERS_FOR_CLV} are needed to validate CLV")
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
        raise ClvSkipped(f"Gamma-Gamma fit is degenerate (q={q_:.3f} <= 1); expected spend is undefined")
    implied_mean = p_ * v_ / (q_ - 1)
    s["expected_order_value"] = ggf.conditional_expected_average_profit(s.frequency, s.monetary_value)
    if (s["expected_order_value"] <= 0).any():
        raise ClvSkipped("Gamma-Gamma produced non-positive expected order values")
    s["clv_12m"] = ggf.customer_lifetime_value(bgf, s.frequency, s.recency, s["T"], s.monetary_value,
                                               time=12, freq="D", discount_rate=0.01)
    validation["gamma_gamma_freq_monetary_corr"] = round(corr, 4)  # assumption: near 0
    validation["gamma_gamma_implied_mean_order_value"] = round(implied_mean, 2)
    validation["observed_mean_repeat_order_value"] = round(float(rep.monetary_value.mean()), 2)
    validation["repeat_customers_for_gamma_gamma"] = int(len(rep))
    return s, validation


def main():
    cfg = load_config()
    path, out_dir = warehouse_path(), cfg.customer_value_dir
    os.makedirs(out_dir, exist_ok=True)
    obs_end, cal_end = observation_window(path)
    tx = load_transactions(path, obs_end)
    n_customers = tx.customer_unique_id.nunique()
    print(f"{len(tx):,} delivered orders from {n_customers:,} customers, through {obs_end.date()}")
    if n_customers < MIN_CUSTOMERS_FOR_SEGMENTS:
        summary = {"status": "skipped", "reason": f"only {n_customers} customers; at least "
                   f"{MIN_CUSTOMERS_FOR_SEGMENTS} are needed for segmentation"}
        with open(f"{out_dir}/summary.json", "w") as f:
            json.dump(summary, f, indent=2)
        with duckdb.connect(path) as conn:   # don't leave results from an earlier run behind
            conn.execute("DROP TABLE IF EXISTS ml_outputs.customer_segments")
        print(f"Customer value skipped: {summary['reason']}")
        return

    rfm, prof, sil, k = rfm_segments(tx, obs_end)
    print(f"\nK-Means silhouette by k: {sil}  -> k = {k}")
    print(prof.sort_values("total_spend", ascending=False).round(3).to_string())

    clv_cols = ["p_alive", "pred_purchases_365d", "expected_order_value", "clv_12m"]
    try:
        s, val = clv_models(tx, obs_end, cal_end)
        val["status"] = "trained"
        print("\nBG/NBD out-of-time validation:\n" + json.dumps(val, indent=2))
    except ClvSkipped as e:
        s, val = pd.DataFrame(index=rfm.index, columns=clv_cols, dtype=float), {"status": "skipped", "reason": str(e)}
        print(f"\nCLV skipped: {e}")

    out = rfm[["recency_days", "frequency", "monetary", "segment"]].join(s[clv_cols]).reset_index()
    out = out.round({"monetary": 2, "p_alive": 4, "pred_purchases_365d": 4,
                     "expected_order_value": 2, "clv_12m": 2})
    with duckdb.connect(path) as conn:
        conn.execute("CREATE SCHEMA IF NOT EXISTS ml_outputs")
        conn.register("seg_df", out)
        conn.execute("CREATE OR REPLACE TABLE ml_outputs.customer_segments AS SELECT * FROM seg_df")

    summary = {"status": "trained", "store": cfg.name, "silhouette_by_k": sil, "k": k,
               "observation_end": str(obs_end.date()), "calibration_end": str(cal_end.date()),
               "segments": prof.reset_index().round(3).to_dict(orient="records"), "bgnbd_validation": val}
    with open(f"{out_dir}/summary.json", "w") as f:
        json.dump(summary, f, indent=2, default=float)

    mlflow.set_tracking_uri(TRACKING_URI)
    mlflow.set_experiment(f"{cfg.slug}_customer_value")
    with mlflow.start_run(run_name="rfm_kmeans_bgnbd"):
        mlflow.log_params({"k": k, "calibration_end": str(cal_end.date()), "observation_end": str(obs_end.date())})
        mlflow.log_metrics({"silhouette": sil[k], **{k_: v for k_, v in val.items()
                                                      if isinstance(v, (int, float)) and not isinstance(v, bool)}})
        mlflow.log_artifact(f"{out_dir}/summary.json")
    print(f"\nWrote {len(out):,} rows to ml_outputs.customer_segments")


if __name__ == "__main__":
    main()
