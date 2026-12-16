import numpy as np
import pandas as pd
from sklearn.metrics import f1_score
from sklearn.preprocessing import LabelEncoder
from xgboost import XGBClassifier

base = r"C:\Users\User\Documents\GitHub\ngn-5g-ai-monitoring\data\external\PFCP\Balanced TCP-IP Layer\Balanced TCP-IP Layer"
id_cols = ["Unnamed: 0", "Flow ID", "Src IP", "Src Port", "Dst IP", "Dst Port", "Timestamp"]

def clean(df):
    df = df.drop(columns=id_cols)
    y = df["Label"]
    X = df.drop(columns=["Label"]).replace([np.inf, -np.inf], np.nan).fillna(0)
    return X, y

results = {}
for w in [15, 20, 60, 120, 240]:
    folder = base + "\\" + str(w) + "-sec-CSV"
    tr = pd.read_csv(folder + "\\Training\\Training_" + str(w) + "s.csv")
    te = pd.read_csv(folder + "\\Testing\\Testing_" + str(w) + "s.csv")

    X_tr, y_tr = clean(tr)
    X_te, y_te = clean(te)
    useless = [c for c in X_tr.columns if X_tr[c].nunique() == 1]
    X_tr = X_tr.drop(columns=useless)
    X_te = X_te.drop(columns=useless)

    le = LabelEncoder().fit(y_tr)
    m = XGBClassifier(n_estimators=300, max_depth=6, learning_rate=0.1, random_state=42)
    m.fit(X_tr, le.transform(y_tr))
    score = f1_score(le.transform(y_te), m.predict(X_te), average="macro")

    results[w] = round(score, 3)
    print(w, "sec:", len(X_tr), "train flows, macro F1 =", round(score, 3))

print(results)