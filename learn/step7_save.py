import glob, json, os
import numpy as np
import pandas as pd
import joblib
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

root = r"C:\Users\User\Documents\GitHub\ngn-5g-ai-monitoring\data\external\PFCP"
files = glob.glob(root + r"\PFCP Session *\*\*\*\120-sec-CSV\*.csv")

tables = [pd.read_csv(f, low_memory=False) for f in files]
raw = pd.concat(tables, ignore_index=True)

id_cols = ["Unnamed: 0", "Flow ID", "Src IP", "Src Port", "Dst IP", "Dst Port", "Timestamp"]
feat = raw.drop(columns=[c for c in id_cols if c in raw.columns])
feat = feat.drop(columns=["Label"]).select_dtypes("number")
feat = feat.replace([np.inf, -np.inf], np.nan).fillna(0)
feat = feat.drop(columns=[c for c in feat.columns if feat[c].nunique() == 1])

is_attack = (raw["Label"] == "Malicious").values

os.makedirs("models/saved", exist_ok=True)

# 1. supervised model, trained on ALL data now (this is the final one)
xgb = XGBClassifier(n_estimators=300, max_depth=6, learning_rate=0.1, random_state=42)
xgb.fit(feat, is_attack)
joblib.dump(xgb, "models/saved/xgb.joblib")

# 2. autoencoder, trained on normal flows only
N = feat[~is_attack]
sc = StandardScaler().fit(np.log1p(np.abs(N)))
A = np.clip(sc.transform(np.log1p(np.abs(N))), -8, 8)

ae = MLPRegressor(hidden_layer_sizes=(32, 8, 32), max_iter=300, random_state=0)
ae.fit(A, A)

err_tr = ((ae.predict(A) - A) ** 2).mean(1)
threshold = float(np.percentile(err_tr, 99.5))      # our tuned value

joblib.dump(ae, "models/saved/autoencoder.joblib")
joblib.dump(sc, "models/saved/scaler.joblib")

# 3. the settings the other parts need
meta = {"features": list(feat.columns),
        "ae_threshold": threshold,
        "window_seconds": 120}
with open("models/saved/meta.json", "w") as f:
    json.dump(meta, f, indent=2)

print("saved", len(feat.columns), "features, threshold", round(threshold, 5))
print("files:", os.listdir("models/saved"))
