"""Customer segments and CLV validation for each store that has them."""

import os

import duckdb
from _repo import STORES, emit, read_json, store

out = []
for path in STORES:
    cfg = store(path)
    summary = read_json(os.path.join(cfg.customer_value_dir, "summary.json"))
    if not summary or not os.path.exists(cfg.duckdb_path):
        continue
    entry = {"store": cfg.name, "slug": cfg.slug, "currency": cfg.currency_symbol, "status": summary.get("status"),
             "reason": summary.get("reason")}
    if summary.get("status") == "trained":
        with duckdb.connect(cfg.duckdb_path, read_only=True) as c:
            seg = c.execute("""
                SELECT segment, count(*) AS customers, median(recency_days) AS median_recency_days,
                       avg(frequency) AS avg_orders, median(monetary) AS median_spend,
                       sum(monetary) AS total_spend, avg(clv_12m) AS avg_clv_12m,
                       avg(pred_purchases_365d) AS expected_purchases_12m
                FROM ml_outputs.customer_segments GROUP BY 1 ORDER BY total_spend DESC""").df()
        entry.update(segments=seg.to_dict(orient="records"), validation=summary.get("bgnbd_validation"),
                     k=summary.get("k"), silhouette=summary.get("silhouette_by_k"))
    out.append(entry)
emit(out)
