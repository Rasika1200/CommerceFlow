"""Decision analysis: policy curves, observed costs of a late order, model card numbers."""

import os

import pandas as pd
from _repo import emit, read_json, store

cfg = store("configs/olist.yml")
d = os.path.join(cfg.artifacts_dir, "decision")
meta = read_json(os.path.join(cfg.late_model_dir, "metadata.json"), {})
best = meta.get("model_name")
emit({
    "facts": read_json(os.path.join(d, "decision_facts.json"), {}),
    "curves": pd.read_parquet(os.path.join(d, "policy_curves.parquet")).to_dict(orient="records"),
    "model": {
        "name": best, "test_start": meta.get("test_start"), "cv_folds": meta.get("cv_folds"),
        "test": meta.get("test", {}), "shap": meta.get("shap_mean_abs", {}),
        "cv": meta.get("cv", {}),
    },
})
