"""
From risk score to decision: what is it worth to act on late-delivery risk?

Scenario: an operations team can intervene on a fixed share of each day's new orders
(nudge the seller, upgrade the carrier, message the customer). Each day it picks the
orders a policy ranks riskiest. Policies compared on the untouched test period:
  model   - the trained late-delivery model
  rule    - one-feature rule: tightest promise relative to the route's history
  random  - no targeting (expected value)

Measured from data (test period, observed outcomes):
  late orders reached by each policy at each daily capacity (1% to 30%)
Measured from data (all delivered orders), with 95% confidence intervals:
  1-star review rate for late vs on-time orders
  180-day repurchase rate after a customer's first order, late vs on-time
Assumed, and exposed as inputs on the site because the data cannot tell us:
  how often an intervention actually turns a late order into an on-time one
  the cost of an intervention and the value of avoiding a 1-star review

Outputs (artifacts/<store>/decision/): policy_curves.parquet, decision_facts.json
Usage: PYTHONPATH=. python ml/decision_policy.py
"""

import json
import math
import os

import duckdb
import numpy as np
import pandas as pd

from commerceflow.config import load_config, warehouse_path

CAPACITIES = [round(x, 3) for x in np.arange(0.01, 0.301, 0.01)]
SEED = 42


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float, float]:
    if n == 0:
        return (float("nan"),) * 3
    p = k / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, centre - half, centre + half


def diff_ci(k1, n1, k2, n2, z=1.96):
    p1, p2 = k1 / n1, k2 / n2
    se = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    return p1 - p2, p1 - p2 - z * se, p1 - p2 + z * se


def policy_curves(pred: pd.DataFrame) -> pd.DataFrame:
    """Each day, take the top `cap` share of that day's orders by each policy's score."""
    pred = pred.copy()
    pred["day"] = pd.to_datetime(pred.order_purchase_at).dt.date
    rng = np.random.default_rng(SEED)
    pred["tiebreak"] = rng.random(len(pred))
    total_late = int(pred.is_late.sum())
    rows = []
    for policy in ("model_score", "rule_score"):
        ranked = pred.sort_values(["day", policy, "tiebreak"], ascending=[True, False, True])
        ranked["rank_in_day"] = ranked.groupby("day").cumcount() + 1
        ranked["day_size"] = ranked.groupby("day").order_id.transform("size")
        for cap in CAPACITIES:
            picked = ranked[ranked.rank_in_day <= np.ceil(cap * ranked.day_size)]
            caught = int(picked.is_late.sum())
            rows.append({"policy": policy.replace("_score", ""), "capacity": cap,
                         "orders_flagged": len(picked), "late_caught": caught,
                         "recall": caught / total_late, "precision": caught / max(1, len(picked))})
    base = pred.is_late.mean()
    for cap in CAPACITIES:
        flagged = int(sum(np.ceil(cap * n) for n in pred.groupby("day").size()))
        rows.append({"policy": "random", "capacity": cap, "orders_flagged": flagged,
                     "late_caught": flagged * base, "recall": flagged * base / total_late, "precision": base})
    return pd.DataFrame(rows)


def observed_costs(path: str) -> dict:
    with duckdb.connect(path, read_only=True) as c:
        rev = c.execute("""
            SELECT is_on_time_delivery AS on_time, count(*) AS n,
                   count(*) FILTER (WHERE avg_review_score = 1) AS one_star,
                   avg(avg_review_score) AS avg_review
            FROM main_marts.fact_orders
            WHERE order_status = 'delivered' AND is_on_time_delivery IS NOT NULL AND avg_review_score IS NOT NULL
            GROUP BY 1""").df().set_index("on_time")
        rep = c.execute("""
            WITH o AS (SELECT customer_unique_id, order_purchase_at, is_on_time_delivery,
                              row_number() OVER (PARTITION BY customer_unique_id ORDER BY order_purchase_at) AS rn
                       FROM main_marts.fact_orders WHERE order_status = 'delivered'),
                 lim AS (SELECT max(order_purchase_at) - INTERVAL 180 DAY AS cutoff FROM o),
                 f AS (SELECT * FROM o, lim WHERE rn = 1 AND is_on_time_delivery IS NOT NULL
                       AND order_purchase_at < lim.cutoff)
            SELECT f.is_on_time_delivery AS on_time, count(*) AS n,
                   count(*) FILTER (WHERE EXISTS (SELECT 1 FROM o WHERE o.customer_unique_id = f.customer_unique_id
                        AND o.rn = 2 AND o.order_purchase_at <= f.order_purchase_at + INTERVAL 180 DAY)) AS came_back
            FROM f GROUP BY 1""").df().set_index("on_time")
        aov = c.execute("SELECT avg(total_payment_amount) FROM main_marts.fact_orders "
                        "WHERE order_status = 'delivered'").fetchone()[0]

    def rate(df, flag, col):
        return wilson(int(df.loc[flag, col]), int(df.loc[flag, "n"]))

    d1 = diff_ci(int(rev.loc[False, "one_star"]), int(rev.loc[False, "n"]),
                 int(rev.loc[True, "one_star"]), int(rev.loc[True, "n"]))
    d2 = diff_ci(int(rep.loc[False, "came_back"]), int(rep.loc[False, "n"]),
                 int(rep.loc[True, "came_back"]), int(rep.loc[True, "n"]))
    return {
        "one_star_rate": {"late": rate(rev, False, "one_star"), "on_time": rate(rev, True, "one_star"),
                          "difference_late_minus_on_time": d1,
                          "n": {"late": int(rev.loc[False, "n"]), "on_time": int(rev.loc[True, "n"])}},
        "avg_review": {"late": float(rev.loc[False, "avg_review"]), "on_time": float(rev.loc[True, "avg_review"])},
        "repurchase_180d_after_first_order": {
            "late": rate(rep, False, "came_back"), "on_time": rate(rep, True, "came_back"),
            "difference_late_minus_on_time": d2,
            "n": {"late": int(rep.loc[False, "n"]), "on_time": int(rep.loc[True, "n"])},
            "significant": not (d2[1] <= 0 <= d2[2])},
        "average_order_value": float(aov),
    }


def main():
    cfg = load_config()
    pred_path = os.path.join(cfg.late_model_dir, "test_predictions.parquet")
    if not os.path.exists(pred_path):
        print("No late-delivery model predictions for this store; decision analysis skipped.")
        return
    out = os.path.join(cfg.artifacts_dir, "decision")
    os.makedirs(out, exist_ok=True)
    pred = pd.read_parquet(pred_path)
    curves = policy_curves(pred)
    curves.to_parquet(os.path.join(out, "policy_curves.parquet"), index=False)
    facts = observed_costs(warehouse_path())
    facts.update(test_orders=len(pred), test_late=int(pred.is_late.sum()),
                 test_days=int(pd.to_datetime(pred.order_purchase_at).dt.date.nunique()),
                 test_start=str(pd.to_datetime(pred.order_purchase_at).min().date()),
                 test_end=str(pd.to_datetime(pred.order_purchase_at).max().date()),
                 currency_symbol=cfg.currency_symbol)
    with open(os.path.join(out, "decision_facts.json"), "w") as f:
        json.dump(facts, f, indent=2, default=float)

    pivot = curves.pivot(index="capacity", columns="policy", values="recall")
    print("Share of late orders reached, by daily capacity:")
    print(pivot.loc[[0.05, 0.1, 0.15, 0.2, 0.3]].round(3).to_string())
    print(json.dumps({k: facts[k] for k in ("one_star_rate", "repurchase_180d_after_first_order")}, indent=2,
                     default=lambda x: round(float(x), 4)))


if __name__ == "__main__":
    main()
