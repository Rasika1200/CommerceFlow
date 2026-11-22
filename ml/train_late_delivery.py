"""
Train the late-delivery risk model on the dbt feature mart (`main_ml.ml_order_features`).

Protocol (no information from the future is used anywhere):
  * Hold-out test set: purchases from 2018-04-01 onward, scored exactly once.
  * Model selection: rolling-origin cross-validation inside the pre-test period
        fold 1: train < 2017-10-01, validate 2017-10-01 .. 2017-12-31
        fold 2: train < 2018-01-01, validate 2018-01-01 .. 2018-03-31
    Candidates are ranked by mean validation ROC-AUC.
  * The winner is refit on all pre-test data and evaluated on the test set next to a
    base-rate baseline and a one-feature rule (promise slack) so the lift is visible.
  * SHAP explains the final model; MLflow tracks every candidate and registers the winner.

Usage: PYTHONPATH=. python ml/train_late_delivery.py
"""

import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mlflow
import numpy as np
import pandas as pd
import shap
import xgboost as xgb
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from ml.features import CATEGORICAL, FEATURES, NUMERIC, ROBUST_NUMERIC, TARGET, load_order_features, prepare

MODEL_DIR = "./models/late_delivery"
TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db")
TEST_START = pd.Timestamp("2018-04-01")
FOLDS = [("2017-10-01", "2018-01-01"), ("2018-01-01", "2018-04-01")]
SEED = 42


def evaluate(y, p, top_frac=0.10, is_proba=True):
    """Ranking metrics plus the operational view: if ops reviews the riskiest 10% of
    orders, what share of late orders do they catch and how precise is that list."""
    k = max(1, int(len(p) * top_frac))
    top = np.argsort(-p)[:k]
    caught = y[top].sum()
    return {
        "roc_auc": round(roc_auc_score(y, p), 4),
        "pr_auc": round(average_precision_score(y, p), 4),
        "brier": round(brier_score_loss(y, p), 4) if is_proba else None,
        "base_rate": round(float(y.mean()), 4),
        "precision_top10pct": round(caught / k, 4),
        "recall_top10pct": round(caught / max(1, y.sum()), 4),
        "lift_top10pct": round((caught / k) / max(y.mean(), 1e-9), 2),
    }


def xgb_model(features, depth, n, lr, monotone=False, half_life_days=None):
    cons = {"promise_slack_days": -1} if monotone else None
    return {
        "kind": "xgb", "features": features, "half_life_days": half_life_days,
        "params": dict(n_estimators=n, max_depth=depth, learning_rate=lr, subsample=0.8,
                       colsample_bytree=0.8, min_child_weight=20, reg_lambda=2.0,
                       enable_categorical=True, max_cat_to_onehot=1, tree_method="hist",
                       monotone_constraints=cons, random_state=SEED, n_jobs=1),
    }


CANDIDATES = {
    "logreg_all": {"kind": "logreg", "numeric": NUMERIC, "categorical": CATEGORICAL},
    "logreg_robust": {"kind": "logreg", "numeric": ROBUST_NUMERIC, "categorical": []},
    "xgb_all_d3": xgb_model(FEATURES, 3, 300, 0.05),
    "xgb_all_d6": xgb_model(FEATURES, 6, 300, 0.05),
    "xgb_robust_d3": xgb_model(ROBUST_NUMERIC, 3, 300, 0.05),
    "xgb_robust_d3_monotone": xgb_model(ROBUST_NUMERIC, 3, 300, 0.05, monotone=True),
    "xgb_robust_d4_slow": xgb_model(ROBUST_NUMERIC, 4, 600, 0.02, monotone=True),
    # recency-weighted: an order 90 days older than the newest counts half as much
    "xgb_all_d3_recency90": xgb_model(FEATURES, 3, 300, 0.05, half_life_days=90),
    "xgb_robust_d3_recency90": xgb_model(ROBUST_NUMERIC, 3, 300, 0.05, monotone=True, half_life_days=90),
    # transparent rule: tighter promise relative to the route's history = riskier
    "rule_promise_slack": {"kind": "rule"},
    # blend: average percentile rank of the rule and the robust model
    "blend_rule_xgb_robust": {"kind": "blend", "model": "xgb_robust_d3_monotone"},
}


def rule_score(df):
    return -df["promise_slack_days"].fillna(df["promise_slack_days"].median()).to_numpy()


def fit_predict(spec, train, score):
    """Fit a candidate on `train` and return (fitted model, scores for `score`, categories)."""
    if spec["kind"] == "rule":
        return None, rule_score(score), None
    if spec["kind"] == "blend":
        model, p, cats = fit_predict(CANDIDATES[spec["model"]], train, score)
        blended = (pd.Series(p).rank(pct=True) + pd.Series(rule_score(score)).rank(pct=True)) / 2
        return model, blended.to_numpy(), cats
    X_tr = prepare(train)
    cats = {c: list(X_tr[c].cat.categories) for c in CATEGORICAL}
    X_sc = prepare(score, cats)
    y = train[TARGET].to_numpy()
    if spec["kind"] == "logreg":
        cols = spec["numeric"] + spec["categorical"]
        steps = [("num", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), spec["numeric"])]
        if spec["categorical"]:
            steps.append(("cat", OneHotEncoder(handle_unknown="ignore", min_frequency=50), spec["categorical"]))
        model = make_pipeline(ColumnTransformer(steps), LogisticRegression(max_iter=3000, C=0.5))
        obj = {c: "object" for c in spec["categorical"]}
        model.fit(X_tr[cols].astype(obj), y)
        return model, model.predict_proba(X_sc[cols].astype(obj))[:, 1], cats
    weights = None
    if spec.get("half_life_days"):
        age = (train.order_purchase_at.max() - train.order_purchase_at).dt.days.to_numpy()
        weights = 0.5 ** (age / spec["half_life_days"])
    model = xgb.XGBClassifier(**spec["params"])
    model.fit(X_tr[spec["features"]], y, sample_weight=weights)
    return model, model.predict_proba(X_sc[spec["features"]])[:, 1], cats


def main():
    df = load_order_features().sort_values(["order_purchase_at", "order_id"], kind="stable").reset_index(drop=True)
    pre, test = df[df.order_purchase_at < TEST_START], df[df.order_purchase_at >= TEST_START]
    print(f"pre-test {len(pre):,} orders ({pre[TARGET].mean():.1%} late) | "
          f"test {len(test):,} orders ({test[TARGET].mean():.1%} late)")

    mlflow.set_tracking_uri(TRACKING_URI)
    mlflow.set_experiment("late_delivery_risk")

    # --- 1. Rolling-origin CV for model selection (test set untouched) -------------
    cv = {}
    for name, spec in CANDIDATES.items():
        fold_metrics = []
        for start, end in FOLDS:
            tr = pre[pre.order_purchase_at < start]
            va = pre[(pre.order_purchase_at >= start) & (pre.order_purchase_at < end)]
            _, p, _ = fit_predict(spec, tr, va)
            fold_metrics.append(evaluate(va[TARGET].to_numpy(), p, is_proba=spec["kind"] in ("xgb", "logreg")))
        cv[name] = {m: round(float(np.mean([f[m] for f in fold_metrics])), 4)
                    for m in ("roc_auc", "pr_auc", "lift_top10pct")}
        for i, f in enumerate(fold_metrics, 1):
            cv[name][f"fold{i}_roc_auc"] = f["roc_auc"]
            cv[name][f"fold{i}_lift"] = f["lift_top10pct"]
        with mlflow.start_run(run_name=f"cv_{name}"):
            mlflow.log_param("candidate", name)
            mlflow.log_metrics({f"cv_mean_{k}": v for k, v in cv[name].items()})
    cv_table = pd.DataFrame(cv).T.sort_values("roc_auc", ascending=False)
    print("\nRolling-origin CV (mean of 2 folds):\n" + cv_table.to_string())
    best = cv_table.index[0]
    spec = CANDIDATES[best]
    print(f"\nSelected: {best}")

    # --- 2. Refit winner on all pre-test data, score the test set once --------------
    y_te = test[TARGET].to_numpy()
    with mlflow.start_run(run_name=f"final_{best}") as run:
        model, p_te, cats = fit_predict(spec, pre, test)
        results = {
            "base_rate_baseline": evaluate(y_te, np.full(len(y_te), pre[TARGET].mean())),
            "rule_promise_slack": evaluate(y_te, -test["promise_slack_days"].fillna(0).to_numpy(), is_proba=False),
            best: evaluate(y_te, p_te, is_proba=spec["kind"] in ("xgb", "logreg")),
        }
        print("\nHold-out test (Apr-Oct 2018):\n" + pd.DataFrame(results).T.to_string())
        mlflow.log_params({"candidate": best, "train_rows": len(pre), "test_rows": len(test)})
        mlflow.log_metrics({f"test_{k}": v for k, v in results[best].items()})

        os.makedirs(MODEL_DIR, exist_ok=True)
        meta = {"model_name": best, "kind": spec["kind"], "categories": cats,
                "test_start": str(TEST_START.date()), "cv": cv, "test": results,
                "threshold_top10pct": float(np.quantile(p_te, 0.90)),
                "mlflow_run_id": run.info.run_id}

        if spec["kind"] == "xgb":
            feats = spec["features"]
            sample = prepare(test, cats)[feats].sample(min(5000, len(test)), random_state=SEED)
            sv = shap.TreeExplainer(model).shap_values(sample)
            imp = pd.Series(np.abs(sv).mean(axis=0), index=feats).sort_values(ascending=False)
            shap.summary_plot(sv, sample, show=False, max_display=12)
            plt.tight_layout()
            plt.savefig(f"{MODEL_DIR}/shap_summary.png", dpi=120)
            plt.close()
            mlflow.log_artifact(f"{MODEL_DIR}/shap_summary.png")
            model.save_model(f"{MODEL_DIR}/model.json")
            meta.update(features=feats, shap_mean_abs=imp.round(4).head(12).to_dict())
            mlflow.xgboost.log_model(model, name="model", registered_model_name="late_delivery_risk")
            print("\nTop SHAP features:\n" + imp.head(8).round(4).to_string())
        else:
            import joblib
            joblib.dump(model, f"{MODEL_DIR}/model.joblib")
            meta.update(features=spec["numeric"] + spec["categorical"])
            mlflow.sklearn.log_model(model, name="model", registered_model_name="late_delivery_risk")

        with open(f"{MODEL_DIR}/metadata.json", "w") as f:
            json.dump(meta, f, indent=2, default=float)
        mlflow.log_artifact(f"{MODEL_DIR}/metadata.json")


if __name__ == "__main__":
    main()
