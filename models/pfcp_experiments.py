"""First real experiments on the 5GC PFCP Intrusion Detection Dataset (K3Y / SANCUS, Zenodo 7888347).

Usage:
    python models/pfcp_experiments.py <PFCP_ROOT> <OUT_DIR>
PFCP_ROOT contains the extracted folders:
    "Balanced TCP-IP Layer", "Balanced PFCP APP Layer",
    "PFCP Session Deletion DoS Attack", "PFCP Session Establishment DoS Attack",
    "PFCP Session Modification DoS Attack"

Experiments
  E1  5-class attack classification on the provided balanced TCP/IP flow split (CICFlowMeter)
      for every flow-timeout window (15/20/60/120/240 s), 3 models.
  E2  Same task on PFCP application-layer features (protocol message counters).
  E3  Leakage check: duplicates between the provided train and test files, and the effect of
      keeping identifier columns (IP addresses / ports).
  E4  Unknown-attack test (leave-one-attack-out) on the raw per-capture flows:
      train on 3 attack captures, test on the 4th capture whose attack type was never seen.
      XGBoost (supervised) vs autoencoder (trained on normal flows only).
"""
import glob
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (ConfusionMatrixDisplay, classification_report, f1_score,
                             precision_score, recall_score)
from sklearn.pipeline import make_pipeline
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import LabelEncoder, StandardScaler
from xgboost import XGBClassifier

ROOT, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
WINDOWS = [15, 20, 60, 120, 240]
ID_COLS = {"unnamed: 0", "flow id", "src ip", "src port", "dst ip", "dst port", "timestamp",
           "source ip", "destination ip", "source port", "destination port"}
NAMES = {"Normal": "Normal", "Mal_Estab": "Establishment DoS", "Mal_Del": "Deletion DoS",
         "Mal_Mod": "Modification DoS (DROP)", "Mal_Mod2": "Modification DoS (DUPL)"}
summary = {}


def clean(df, keep_ids=False):
    df = df.copy()
    df.columns = [c.strip() for c in df.columns]
    y = df.pop("Label").astype(str).str.strip()
    drop = [c for c in df.columns if c.lower() in ID_COLS and not (keep_ids and c.lower() != "unnamed: 0")]
    X = df.drop(columns=drop)
    for c in X.columns:
        if not pd.api.types.is_numeric_dtype(X[c]):
            if keep_ids and c.lower() in ID_COLS:
                X[c] = X[c].astype("category").cat.codes   # IPs/ports/IDs as numbers the model can memorise
            else:
                X[c] = pd.to_numeric(X[c], errors="coerce")
    X = X.replace([np.inf, -np.inf], np.nan).fillna(0)
    return X, y


def models():
    return {
        "Logistic Regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000)),
        "Random Forest": RandomForestClassifier(n_estimators=300, n_jobs=-1, random_state=0),
        "XGBoost": XGBClassifier(n_estimators=300, max_depth=6, learning_rate=0.1,
                                 tree_method="hist", eval_metric="mlogloss", random_state=0),
    }


def fit_eval(Xtr, ytr, Xte, yte, tag, plot=False):
    enc = LabelEncoder().fit(pd.concat([ytr, yte]))
    cols = [c for c in Xtr.columns if Xtr[c].nunique() > 1]
    res = {}
    for name, m in models().items():
        m.fit(Xtr[cols].values, enc.transform(ytr))
        p = enc.inverse_transform(m.predict(Xte[cols].values))
        res[name] = round(float(f1_score(yte, p, average="macro")), 4)
        if plot and name == "XGBoost":
            fig, ax = plt.subplots(figsize=(7.5, 6.5))
            labels = [l for l in NAMES if l in set(yte)]
            ConfusionMatrixDisplay.from_predictions(yte.map(NAMES), pd.Series(p).map(NAMES),
                                                    labels=[NAMES[l] for l in labels], ax=ax,
                                                    xticks_rotation=35, colorbar=False, cmap="Blues")
            ax.set_title(f"XGBoost confusion matrix – {tag}")
            fig.tight_layout(); fig.savefig(f"{OUT}/{tag}_xgb_confusion.png", dpi=160); plt.close(fig)
            rep = classification_report(yte.map(NAMES), pd.Series(p).map(NAMES), digits=3)
            open(f"{OUT}/{tag}_xgb_report.txt", "w").write(rep)
            imp = pd.Series(m.feature_importances_, index=cols).sort_values(ascending=False).head(12)
            fig, ax = plt.subplots(figsize=(7.5, 5))
            imp[::-1].plot.barh(ax=ax, color="#1f5fa8"); ax.set_xlabel("importance")
            ax.set_title(f"Top features (XGBoost) – {tag}")
            fig.tight_layout(); fig.savefig(f"{OUT}/{tag}_xgb_features.png", dpi=160); plt.close(fig)
            res["_top_features"] = imp.round(4).to_dict()
            res["_report"] = rep
    return res


# ---------------- E1 + E3: balanced TCP/IP layer ----------------
e1, e3 = {}, {}
for w in WINDOWS:
    base = f"{ROOT}/Balanced TCP-IP Layer/Balanced TCP-IP Layer/{w}-sec-CSV"
    tr = pd.read_csv(glob.glob(f"{base}/Training/*.csv")[0], low_memory=False)
    te = pd.read_csv(glob.glob(f"{base}/Testing/*.csv")[0], low_memory=False)
    Xtr, ytr = clean(tr); Xte, yte = clean(te)
    e1[w] = fit_eval(Xtr, ytr, Xte, yte, f"tcpip_{w}s", plot=(w == 120))
    e1[w]["n_train"], e1[w]["n_test"] = len(tr), len(te)
    # leakage checks
    a = Xtr.assign(_y=ytr.values).drop_duplicates()
    b = Xte.assign(_y=yte.values).drop_duplicates()
    overlap = len(b.merge(a, how="inner"))
    both, _ = clean(pd.concat([tr, te], ignore_index=True), keep_ids=True)  # same ID codes in train and test
    Xtr_i, Xte_i = both.iloc[:len(tr)].reset_index(drop=True), both.iloc[len(tr):].reset_index(drop=True)
    with_ids = fit_eval(Xtr_i, ytr, Xte_i, yte, f"tcpip_{w}s_ids")
    e3[w] = {"test_rows_identical_to_a_train_row": int(overlap), "test_rows": len(b),
             "xgb_f1_without_ids": e1[w]["XGBoost"], "xgb_f1_with_ids": with_ids["XGBoost"]}
summary["E1_tcpip_balanced"] = {k: {kk: vv for kk, vv in v.items() if kk != "_report"} for k, v in e1.items()}
summary["E3_leakage"] = e3

# ---------------- E2: PFCP application layer ----------------
e2 = {}
for w in WINDOWS:
    base = f"{ROOT}/Balanced PFCP APP Layer/Balanced PFCP APP Layer/{w}-sec-CSV"
    tr = pd.read_csv(glob.glob(f"{base}/Training/*.csv")[0]); te = pd.read_csv(glob.glob(f"{base}/Testing/*.csv")[0])
    Xtr, ytr = clean(tr); Xte, yte = clean(te)
    e2[w] = fit_eval(Xtr, ytr, Xte, yte, f"pfcpapp_{w}s", plot=(w == 120))
    e2[w]["n_train"], e2[w]["n_test"] = len(tr), len(te)
summary["E2_pfcp_app_balanced"] = {k: {kk: vv for kk, vv in v.items() if kk != "_report"} for k, v in e2.items()}

# window-size chart
fig, ax = plt.subplots(figsize=(7.5, 4.5))
ax.plot(WINDOWS, [e1[w]["XGBoost"] for w in WINDOWS], "o-", label="TCP/IP flow features (CICFlowMeter)", color="#1f5fa8")
ax.plot(WINDOWS, [e2[w]["XGBoost"] for w in WINDOWS], "s-", label="PFCP message counters", color="#d98e04")
ax.set_xlabel("flow timeout window (seconds)"); ax.set_ylabel("macro F1 (XGBoost, test set)")
ax.set_title("Attack classification vs flow window"); ax.set_ylim(0, 1.02); ax.grid(alpha=.3); ax.legend()
fig.tight_layout(); fig.savefig(f"{OUT}/window_vs_f1.png", dpi=160); plt.close(fig)

# ---------------- E4: unknown attack (leave-one-capture-out) ----------------
caps = {"Establishment DoS": "Establishment", "Deletion DoS": "Deletion",
        "Modification DoS (DROP)": "DROP", "Modification DoS (DUPL)": "DUPL"}
frames = []
cap_dirs = [d for d in glob.glob(f"{ROOT}/PFCP Session */*/*") if os.path.isdir(d)]
for name, key in caps.items():
    d = [c for c in cap_dirs if key in os.path.basename(c)]
    assert len(d) == 1, (name, d)
    files = glob.glob(f"{d[0]}/*/120-sec-CSV/*.csv")   # folder name differs: "CiCFlowMeter Flows"/"CiCFlowmeter files"
    assert files, name
    for f in files:
        x = pd.read_csv(f, low_memory=False); x["capture"] = name
        frames.append(x)
raw = pd.concat(frames, ignore_index=True)
raw.columns = [c.strip() for c in raw.columns]
cap = raw.pop("capture")
Xr, yr = clean(raw)
yb = (yr != "Normal").astype(int)
keep = [c for c in Xr.columns if Xr[c].nunique() > 1]
Xr = Xr[keep]


def ae_scores(train_norm, test):
    # Autoencoder = a small neural network that learns to copy NORMAL traffic (32 -> 8 -> 32 neurons).
    # Attack traffic is copied badly -> high error -> alarm.
    sc = StandardScaler().fit(np.log1p(np.abs(train_norm)))
    t = lambda a: np.clip(sc.transform(np.log1p(np.abs(a))), -8, 8)
    A, B = t(train_norm), t(test)
    m = MLPRegressor(hidden_layer_sizes=(32, 8, 32), activation="relu", batch_size=128,
                     max_iter=60, random_state=0)
    m.fit(A, A)  # input = target: learn to rebuild normal traffic
    s_tr = ((m.predict(A) - A) ** 2).mean(1); s_te = ((m.predict(B) - B) ** 2).mean(1)
    return s_te > np.percentile(s_tr, 99)  # threshold = 99th percentile of normal error


e4 = {}
for held in caps:
    tr, te = cap != held, cap == held
    xgb = XGBClassifier(n_estimators=300, max_depth=6, learning_rate=0.1, tree_method="hist",
                        eval_metric="logloss", random_state=0)
    xgb.fit(Xr[tr].values, yb[tr].values)
    px = xgb.predict(Xr[te].values)
    pa = ae_scores(Xr[tr & (yb == 0)].values, Xr[te].values).astype(int)
    yt = yb[te].values
    e4[held] = {"test_flows": int(te.sum()), "attack_flows": int(yt.sum())}
    for nm, p in [("XGBoost", px), ("Autoencoder", pa)]:
        e4[held][nm] = {"recall_attack": round(float(recall_score(yt, p)), 3),
                        "precision_attack": round(float(precision_score(yt, p, zero_division=0)), 3),
                        "false_alarm_rate": round(float(p[yt == 0].mean()), 3)}
summary["E4_unknown_attack_leave_one_out"] = e4

fig, ax = plt.subplots(figsize=(8, 4.6))
idx = np.arange(len(caps)); wdt = 0.36
ax.bar(idx - wdt / 2, [e4[k]["XGBoost"]["recall_attack"] for k in caps], wdt, label="XGBoost (supervised)", color="#1f5fa8")
ax.bar(idx + wdt / 2, [e4[k]["Autoencoder"]["recall_attack"] for k in caps], wdt, label="Autoencoder (normal only)", color="#d98e04")
ax.set_xticks(idx); ax.set_xticklabels(list(caps), rotation=12)
ax.set_ylabel("attack recall on the UNSEEN capture"); ax.set_ylim(0, 1.05); ax.grid(axis="y", alpha=.3)
ax.set_title("Detecting an attack type never seen in training"); ax.legend()
fig.tight_layout(); fig.savefig(f"{OUT}/unknown_attack_recall.png", dpi=160); plt.close(fig)

json.dump(summary, open(f"{OUT}/pfcp_summary.json", "w"), indent=2, default=str)
print(json.dumps(summary, indent=1, default=str))

# leakage chart
fig, ax = plt.subplots(figsize=(7.5, 4.5))
idx = np.arange(len(WINDOWS)); wdt = 0.38
ax.bar(idx - wdt / 2, [e3[w]["xgb_f1_with_ids"] for w in WINDOWS], wdt, color="#c0392b", label="keeping IP addresses / ports (cheating)")
ax.bar(idx + wdt / 2, [e3[w]["xgb_f1_without_ids"] for w in WINDOWS], wdt, color="#1f5fa8", label="behaviour features only (honest)")
ax.set_xticks(idx); ax.set_xticklabels([f"{w}s" for w in WINDOWS]); ax.set_ylim(0, 1.05)
ax.set_ylabel("macro F1 (XGBoost)"); ax.set_xlabel("flow timeout window"); ax.grid(axis="y", alpha=.3)
ax.set_title("Why we remove identifiers: inflated vs honest score"); ax.legend(loc="lower right")
fig.tight_layout(); fig.savefig(f"{OUT}/leakage_ids.png", dpi=160); plt.close(fig)
