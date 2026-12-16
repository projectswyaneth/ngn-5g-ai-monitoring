"""
Step 14 -- PFCP application-layer models.

Steps 1-3 used the "Balanced TCP-IP Layer" CSVs: generic flow statistics
(packet rates, sizes, inter-arrival times) produced by CICFlowMeter. Those
features never look inside the PFCP messages.

This step uses the other feature set in the dataset: "Balanced PFCP APP Layer".
Each row counts how many of each PFCP message type appeared in the window --
how many Session Establishment Requests, how many Heartbeats, and so on.

The question this answers for the report:
    Does reading the protocol beat just watching the traffic shape?

Reference number to beat: TCP-IP layer, 120 s window, XGBoost = 0.867 macro F1.
"""

import glob
import os

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, f1_score
from sklearn.preprocessing import LabelEncoder, StandardScaler
from xgboost import XGBClassifier

# ---------------------------------------------------------------- where the data is
# Change this one line if your folder is somewhere else.
BASE = r"C:\Users\User\Documents\GitHub\ngn-5g-ai-monitoring\data\external\PFCP"
APP = os.path.join(BASE, "Balanced PFCP APP Layer", "Balanced PFCP APP Layer")

# Columns that identify WHO is talking, not HOW they behave.
# We drop them for the same reason as step 3: keeping them is leakage.
ID_COLS = [
    "Unnamed: 0", "flow ID", "source IP", "destination IP",
    "source port", "destination port", "protocol",
]


def load(window):
    """Read the Training and Testing CSVs for one window size."""
    tr = pd.read_csv(os.path.join(APP, f"{window}-sec-CSV", "Training",
                                  f"Training_{window}s.csv"))
    te = pd.read_csv(os.path.join(APP, f"{window}-sec-CSV", "Testing",
                                  f"Testing_{window}s.csv"))
    # The CSV headers have stray spaces (" source IP"). Strip them once, here.
    tr.columns = [c.strip() for c in tr.columns]
    te.columns = [c.strip() for c in te.columns]
    return tr, te


def clean(df):
    """Split into features X and label y, drop ID columns, fix inf/NaN."""
    y = df["Label"]
    X = df.drop(columns=[c for c in ID_COLS + ["Label"] if c in df.columns])
    X = X.apply(pd.to_numeric, errors="coerce")
    X = X.replace([np.inf, -np.inf], np.nan).fillna(0.0)
    return X, y


# ================================================================ main comparison
print("=" * 70)
print("STEP 14 -- PFCP APPLICATION-LAYER FEATURES, 120 s WINDOW")
print("=" * 70)

tr, te = load(120)
Xtr, ytr = clean(tr)
Xte, yte = clean(te)

print(f"\ntrain {Xtr.shape}   test {Xte.shape}")
print("\nlabels in training set:")
print(ytr.value_counts().to_string())

# Drop columns that never change -- they carry no information.
const = [c for c in Xtr.columns if Xtr[c].nunique() == 1]
print(f"\n{len(const)} constant columns dropped:")
for c in const:
    print(f"   {c}")
Xtr = Xtr.drop(columns=const)
Xte = Xte.drop(columns=const)
print(f"\n{Xtr.shape[1]} features kept:")
for c in Xtr.columns:
    print(f"   {c}")

# Labels must be numbers for XGBoost. Fit on train+test together so the
# mapping is identical for both (the mistake we made and fixed in step 3).
le = LabelEncoder().fit(pd.concat([ytr, yte]))
ytr_n, yte_n = le.transform(ytr), le.transform(yte)

# Logistic Regression needs scaled inputs; the tree models do not care.
sc = StandardScaler().fit(Xtr)

models = {
    "Logistic Regression": (LogisticRegression(max_iter=2000), True),
    "Random Forest": (RandomForestClassifier(n_estimators=300, random_state=0), False),
    "XGBoost": (XGBClassifier(n_estimators=300, max_depth=6, learning_rate=0.1,
                              subsample=0.9, colsample_bytree=0.9,
                              random_state=0, eval_metric="mlogloss"), False),
}

print("\n" + "=" * 70)
print("RESULTS -- macro F1 on the held-out test set")
print("=" * 70)

scores, preds = {}, {}
for name, (model, needs_scaling) in models.items():
    A, B = (sc.transform(Xtr), sc.transform(Xte)) if needs_scaling else (Xtr, Xte)
    model.fit(A, ytr_n)
    p = model.predict(B)
    scores[name] = f1_score(yte_n, p, average="macro")
    preds[name] = p
    print(f"  {name:<22} {scores[name]:.3f}")

print(f"\n  {'TCP-IP layer (step 3)':<22} 0.867   <-- the number to beat")

best = max(scores, key=scores.get)
delta = scores[best] - 0.867
print(f"\n  best here: {best} at {scores[best]:.3f} "
      f"({'+' if delta >= 0 else ''}{delta:.3f} vs TCP-IP layer)")

# ---------------------------------------------------------------- where it fails
print("\n" + "=" * 70)
print(f"CONFUSION MATRIX -- {best}")
print("=" * 70)
cm = confusion_matrix(yte_n, preds[best])
names = list(le.classes_)
print("\n" + " " * 12 + "".join(f"{n[:9]:>11}" for n in names) + "   <- predicted")
for i, n in enumerate(names):
    print(f"{n:<12}" + "".join(f"{v:>11}" for v in cm[i]))
print("^ actual")

errors = cm.sum() - np.trace(cm)
print(f"\n{errors} wrong out of {cm.sum()}")

# Step 3 found Mod vs Mod2 was 44 of 74 errors. Check the same pair here.
if "Mal_Mod" in names and "Mal_Mod2" in names:
    i, j = names.index("Mal_Mod"), names.index("Mal_Mod2")
    pair = cm[i][j] + cm[j][i]
    print(f"Mal_Mod <-> Mal_Mod2 confusion: {pair} of those {errors}")
    print("  (TCP-IP layer: 44 of 74 -- this pair was its biggest weakness)")

print("\n" + classification_report(yte, le.inverse_transform(preds[best]), digits=3))

# ---------------------------------------------------------------- what mattered
print("=" * 70)
print("TOP 10 FEATURES")
print("=" * 70)
xgb = models["XGBoost"][0]
imp = pd.Series(xgb.feature_importances_, index=Xtr.columns).sort_values(ascending=False)
for name, v in imp.head(10).items():
    print(f"  {v:.4f}  {name}")

# ---------------------------------------------------------------- window sweep
print("\n" + "=" * 70)
print("WINDOW SWEEP -- PFCP app layer vs TCP-IP layer")
print("=" * 70)

tcpip = {15: 0.794, 20: None, 60: 0.834, 120: 0.867, 240: 0.845}
print(f"\n  {'window':<10}{'app layer':>12}{'TCP-IP layer':>15}")
sweep = {}
for w in (15, 20, 60, 120, 240):
    try:
        a, b = load(w)
        Xa, ya = clean(a)
        Xb, yb = clean(b)
        drop = [c for c in Xa.columns if Xa[c].nunique() == 1]
        Xa, Xb = Xa.drop(columns=drop), Xb.drop(columns=drop)
        enc = LabelEncoder().fit(pd.concat([ya, yb]))
        m = XGBClassifier(n_estimators=300, max_depth=6, learning_rate=0.1,
                          subsample=0.9, colsample_bytree=0.9,
                          random_state=0, eval_metric="mlogloss")
        m.fit(Xa, enc.transform(ya))
        s = f1_score(enc.transform(yb), m.predict(Xb), average="macro")
        sweep[w] = s
        other = f"{tcpip[w]:.3f}" if tcpip[w] is not None else "-"
        print(f"  {str(w) + 's':<10}{s:>12.3f}{other:>15}")
    except FileNotFoundError:
        print(f"  {str(w) + 's':<10}{'(missing)':>12}")

if sweep:
    bw = max(sweep, key=sweep.get)
    print(f"\n  best window for the app layer: {bw}s at {sweep[bw]:.3f}")

print("\nDone.")
