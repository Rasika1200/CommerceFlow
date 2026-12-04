"""
Train the late-delivery risk model on the dbt feature mart (`main_ml.ml_order_features`).

Protocol (no information from the future is used anywhere):
  * Hold-out test set: the latest third of labeled orders (or the store config's
    ml.late_delivery.test_start), scored exactly once.
  * Model selection: rolling-origin cross-validation inside the pre-test period, two
    consecutive validation windows before the test start (or ml.late_delivery.cv_folds).
    Candidates are ranked by mean validation ROC-AUC.
  * The model is only trained when the data can support it (enough labeled orders and
    enough late ones in every window); otherwise it writes a "skipped" status with the
    reason, which the dashboard and API show instead of a model.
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

from commerceflow.config import load_config
from ml.features import CATEGORICAL, FEATURES, NUMERIC, ROBUST_NUMERIC, TARGET, load_order_features, prepare

TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db")
SEED = 42
MIN_LABELED_ORDERS = 2000
MIN_LATE_PER_WINDOW = 30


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


def choose_splits(df: pd.DataFrame, settings: dict):
    """Test start and two CV windows: from the store config if pinned, otherwise at the
    45th, 56th and 67th percentiles of purchase time (latest third is the test set)."""
    if settings.get("test_start"):
        test_start = pd.Timestamp(settings["test_start"])
        folds = [(pd.Timestamp(a), pd.Timestamp(b)) for a, b in settings["cv_folds"]]
        return test_start, folds
    q = df.order_purchase_at.quantile([0.45, 0.56, 0.67]).dt.normalize()
    return q.iloc[2], [(q.iloc[0], q.iloc[1]), (q.iloc[1], q.iloc[2])]


def write_skipped(model_dir: str, reason: str) -> None:
    os.makedirs(model_dir, exist_ok=True)
    with open(f"{model_dir}/metadata.json", "w") as f:
        json.dump({"status": "skipped", "reason": reason}, f, indent=2)
    for stale in ("model.json", "model.joblib", "shap_summary.png"):
        if os.path.exists(f"{model_dir}/{stale}"):
            os.remove(f"{model_dir}/{stale}")
    print(f"Late-delivery model skipped: {reason}")


def main():
    cfg = load_config()
    MODEL_DIR = cfg.late_model_dir
    df = load_order_features().sort_values(["order_purchase_at", "order_id"], kind="stable").reset_index(drop=True)
    if len(df) < MIN_LABELED_ORDERS:
        return write_skipped(MODEL_DIR, f"only {len(df):,} orders have both a delivery outcome and a promised "
                             f"delivery date; at least {MIN_LABELED_ORDERS:,} are needed")
    TEST_START, FOLDS = choose_splits(df, cfg.ml.get("late_delivery", {}))
    pre, test = df[df.order_purchase_at < TEST_START], df[df.order_purchase_at >= TEST_START]
    windows = [pre[(pre.order_purchase_at >= a) & (pre.order_purchase_at < b)] for a, b in FOLDS] + [test]
    thin = [int(w[TARGET].sum()) for w in windows if w[TARGET].sum() < MIN_LATE_PER_WINDOW]
    if thin:
        return write_skipped(MODEL_DIR, f"too few late orders to train and evaluate reliably "
                             f"(a time window has {min(thin)}; at least {MIN_LATE_PER_WINDOW} needed)")
    print(f"pre-test {len(pre):,} orders ({pre[TARGET].mean():.1%} late) | "
          f"test {len(test):,} orders ({test[TARGET].mean():.1%} late), test starts {TEST_START.date()}")

    mlflow.set_tracking_uri(TRACKING_URI)
    mlflow.set_experiment(f"{cfg.slug}_late_delivery_risk")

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
        print(f"\nHold-out test (from {TEST_START.date()}):\n" + pd.DataFrame(results).T.to_string())
        mlflow.log_params({"candidate": best, "train_rows": len(pre), "test_rows": len(test)})
        mlflow.log_metrics({f"test_{k}": v for k, v in results[best].items()})

        os.makedirs(MODEL_DIR, exist_ok=True)
        meta = {"status": "trained", "store": cfg.name, "model_name": best, "kind": spec["kind"], "categories": cats,
                "test_start": str(TEST_START.date()),
                "cv_folds": [[str(a.date()), str(b.date())] for a, b in FOLDS], "cv": cv, "test": results,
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
            mlflow.xgboost.log_model(model, name="model", registered_model_name=f"{cfg.slug}_late_delivery_risk")
            print("\nTop SHAP features:\n" + imp.head(8).round(4).to_string())
        else:
            import joblib
            joblib.dump(model, f"{MODEL_DIR}/model.joblib")
            meta.update(features=spec["numeric"] + spec["categorical"])
            mlflow.sklearn.log_model(model, name="model", registered_model_name=f"{cfg.slug}_late_delivery_risk")

        # Per-order test-period scores, used by the decision analysis (ml/decision_policy.py)
        pd.DataFrame({
            "order_id": test["order_id"].to_numpy(), "order_purchase_at": test["order_purchase_at"].to_numpy(),
            "is_late": y_te, "model_score": p_te, "rule_score": rule_score(test),
        }).to_parquet(f"{MODEL_DIR}/test_predictions.parquet", index=False)
        with open(f"{MODEL_DIR}/metadata.json", "w") as f:
            json.dump(meta, f, indent=2, default=float)
        mlflow.log_artifact(f"{MODEL_DIR}/metadata.json")


if __name__ == "__main__":
    main()
