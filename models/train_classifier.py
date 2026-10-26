"""Model 1: XGBoost classifier + Random Forest and Logistic Regression baselines.

Usage:
    python models/train_classifier.py data/processed/cgad_clean.parquet --name cgad
    python models/train_classifier.py data/processed/own_flows_clean.parquet --name own

If the table has a 'group' column (session or file), the test set is made of whole
groups the model never saw (honest evaluation). Otherwise a stratified random split is used.
Outputs go to results/ and models/saved/.
"""
import argparse
import json
import os
import time

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import ConfusionMatrixDisplay, classification_report, f1_score
from sklearn.model_selection import GroupShuffleSplit, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.utils.class_weight import compute_sample_weight
from xgboost import XGBClassifier


def split(df, test_size=0.25, seed=42):
    if "group" in df and df["group"].nunique() >= 3:
        gss = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=seed)
        tr, te = next(gss.split(df, groups=df["group"]))
        return df.iloc[tr], df.iloc[te], "by group"
    tr, te = train_test_split(df, test_size=test_size, random_state=seed, stratify=df["label"])
    return tr, te, "stratified random (no group column)"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data"); ap.add_argument("--name", default="run")
    ap.add_argument("--max-rows", type=int, default=0, help="sample rows for a quick test")
    a = ap.parse_args()
    os.makedirs("results", exist_ok=True); os.makedirs("models/saved", exist_ok=True)

    df = pd.read_parquet(a.data) if a.data.endswith(".parquet") else pd.read_csv(a.data)
    if a.max_rows and len(df) > a.max_rows:
        df = df.sample(a.max_rows, random_state=0)
    train, test, how = split(df)
    feats = [c for c in df.columns if c not in ("label", "group")]
    enc = LabelEncoder().fit(df["label"])
    Xtr, Xte = train[feats].values, test[feats].values
    ytr, yte = enc.transform(train["label"]), enc.transform(test["label"])
    w = compute_sample_weight("balanced", ytr)          # handles class imbalance
    print(f"split: {how} | train {len(train)} | test {len(test)} | classes {list(enc.classes_)}")

    models = {
        "xgboost": XGBClassifier(n_estimators=300, max_depth=6, learning_rate=0.1,
                                 tree_method="hist", eval_metric="mlogloss"),
        "random_forest": RandomForestClassifier(n_estimators=200, n_jobs=-1, random_state=0),
        "logistic_regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)),
    }
    summary = {}
    for name, m in models.items():
        t0 = time.time()
        if name == "logistic_regression":
            m.fit(Xtr, ytr, logisticregression__sample_weight=w)
        else:
            m.fit(Xtr, ytr, sample_weight=w)
        fit_s = time.time() - t0
        t0 = time.time(); pred = m.predict(Xte); pred_s = time.time() - t0
        labels_present = np.unique(np.concatenate([yte, pred]))
        rep = classification_report(yte, pred, labels=labels_present,
                                    target_names=enc.classes_[labels_present], zero_division=0)
        macro = f1_score(yte, pred, average="macro")
        summary[name] = {"macro_f1": round(float(macro), 4), "fit_seconds": round(fit_s, 2),
                         "predict_ms_per_row": round(1000 * pred_s / max(len(Xte), 1), 4)}
        print(f"\n=== {name} === macro F1 {macro:.4f}\n{rep}")
        with open(f"results/{a.name}_{name}_report.txt", "w") as f:
            f.write(f"split: {how}\n{rep}")
        fig, ax = plt.subplots(figsize=(7, 6))
        ConfusionMatrixDisplay.from_predictions(enc.inverse_transform(yte), enc.inverse_transform(pred),
                                                ax=ax, xticks_rotation=45, colorbar=False)
        ax.set_title(f"{a.name} – {name}")
        fig.tight_layout(); fig.savefig(f"results/{a.name}_{name}_confusion.png", dpi=150); plt.close(fig)

    xgb = models["xgboost"]
    imp = pd.Series(xgb.feature_importances_, index=feats).sort_values(ascending=False).head(20)
    imp.to_csv(f"results/{a.name}_xgboost_feature_importance.csv")
    fig, ax = plt.subplots(figsize=(7, 6))
    imp[::-1].plot.barh(ax=ax); ax.set_title(f"{a.name} – top features (XGBoost)")
    fig.tight_layout(); fig.savefig(f"results/{a.name}_xgboost_features.png", dpi=150); plt.close(fig)
    joblib.dump({"model": xgb, "features": feats, "classes": list(enc.classes_)},
                f"models/saved/{a.name}_xgboost.joblib")
    json.dump(summary, open(f"results/{a.name}_summary.json", "w"), indent=2)
    print("\nsummary:", json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
