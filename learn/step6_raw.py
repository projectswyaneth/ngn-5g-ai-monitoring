import glob
import numpy as np
import pandas as pd
from sklearn.metrics import recall_score, roc_auc_score
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

root = r"C:\Users\User\Documents\GitHub\ngn-5g-ai-monitoring\data\external\PFCP"

pattern = root + r"\PFCP Session *\*\*\*\120-sec-CSV\*.csv"
files = glob.glob(pattern)
print("files found:", len(files))


def which_attack(path):
    p = path.upper()
    if "ESTABLISHMENT" in p:
        return "Establishment"
    if "DELETION" in p:
        return "Deletion"
    if "DROP" in p:
        return "Modification-DROP"
    if "DUPL" in p:
        return "Modification-DUPL"
    return "Unknown"


tables = []
for f in files:
    d = pd.read_csv(f, low_memory=False)
    d["capture"] = which_attack(f)
    tables.append(d)

raw = pd.concat(tables, ignore_index=True)
print("total rows:", len(raw))
print(raw["capture"].value_counts())
print(raw["Label"].value_counts())

id_cols = ["Unnamed: 0", "Flow ID", "Src IP", "Src Port", "Dst IP", "Dst Port", "Timestamp"]

feat = raw.drop(columns=[c for c in id_cols if c in raw.columns])
feat = feat.drop(columns=["Label", "capture"])
feat = feat.select_dtypes("number")
feat = feat.replace([np.inf, -np.inf], np.nan).fillna(0)

is_attack = (raw["Label"] == "Malicious").values
captures = raw["capture"].values

useless = [c for c in feat.columns if feat[c].nunique() == 1]
feat = feat.drop(columns=useless)
print("features after cleaning:", feat.shape)

held_list = ["Establishment", "Deletion", "Modification-DROP", "Modification-DUPL"]


print("\n--- XGBoost ---")
for held in held_list:
    test_rows = (captures == held)
    train_rows = ~test_rows

    m = XGBClassifier(n_estimators=300, max_depth=6, learning_rate=0.1, random_state=42)
    m.fit(feat[train_rows], is_attack[train_rows])
    pred = m.predict(feat[test_rows])

    y_te = is_attack[test_rows]
    print(held, "| caught:", round(recall_score(y_te, pred), 3),
          "| false alarms:", round(pred[~y_te].mean(), 3))

print("\n--- Autoencoder ---")
for held in held_list:
    test_rows = (captures == held)
    train_rows = ~test_rows

    normal_rows = train_rows & ~is_attack
    N = feat[normal_rows]

    sc = StandardScaler().fit(np.log1p(np.abs(N)))
    prep = lambda a: np.clip(sc.transform(np.log1p(np.abs(a))), -8, 8)
    A, B = prep(N), prep(feat[test_rows])

    ae = MLPRegressor(hidden_layer_sizes=(32, 8, 32), max_iter=300, random_state=0)
    ae.fit(A, A)

    err_tr = ((ae.predict(A) - A) ** 2).mean(1)
    err_te = ((ae.predict(B) - B) ** 2).mean(1)
    alarm = err_te > np.percentile(err_tr, 99)

    y_te = is_attack[test_rows]
    print(held,
          "| AUC:", round(roc_auc_score(y_te, err_te), 3),
          "| caught:", round(recall_score(y_te, alarm), 3),
          "| false alarms:", round(alarm[~y_te].mean(), 3))


print("\n--- Threshold sweep: Establishment ---")
held = "Establishment"
test_rows = (captures == held)
normal_rows = (~test_rows) & ~is_attack

sc = StandardScaler().fit(np.log1p(np.abs(feat[normal_rows])))
prep = lambda a: np.clip(sc.transform(np.log1p(np.abs(a))), -8, 8)
A, B = prep(feat[normal_rows]), prep(feat[test_rows])

ae = MLPRegressor(hidden_layer_sizes=(32, 8, 32), max_iter=300, random_state=0)
ae.fit(A, A)
err_tr = ((ae.predict(A) - A) ** 2).mean(1)
err_te = ((ae.predict(B) - B) ** 2).mean(1)
y_te = is_attack[test_rows]

for p in [90, 95, 97, 99, 99.5, 99.9]:
    alarm = err_te > np.percentile(err_tr, p)
    print("percentile", p,
          "| caught:", round(recall_score(y_te, alarm), 3),
          "| false alarms:", round(alarm[~y_te].mean(), 3))