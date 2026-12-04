"""Data-quality and capability reports for every built store, plus project facts."""

import json
import os

from _repo import ROOT, STORES, emit, read_json, store

stores = []
for path in STORES:
    cfg = store(path)
    rep = read_json(cfg.quality_report_path)
    if rep:
        late = read_json(os.path.join(cfg.late_model_dir, "metadata.json"), {})
        cv = read_json(os.path.join(cfg.customer_value_dir, "summary.json"), {})
        clv = (cv.get("bgnbd_validation") or {})
        stores.append({"config": path, "slug": cfg.slug, "currency": cfg.currency_code, **rep,
                       # what actually happened at training time, not just eligibility
                       "outcomes": {
                           "late_delivery_model": {"status": late.get("status"), "reason": late.get("reason")},
                           "customer_segments": {"status": cv.get("status"), "reason": cv.get("reason")},
                           "clv": {"status": clv.get("status", cv.get("status")), "reason": clv.get("reason", cv.get("reason"))},
                       }})

manifest = os.path.join(ROOT, "transformations", "target", "manifest.json")
dbt = {}
if os.path.exists(manifest):
    with open(manifest) as f:
        nodes = json.load(f)["nodes"].values()
    dbt = {"models": sum(n["resource_type"] == "model" for n in nodes),
           "tests": sum(n["resource_type"] == "test" for n in nodes),
           "snapshots": sum(n["resource_type"] == "snapshot" for n in nodes)}
emit({"stores": stores, "dbt": dbt})
