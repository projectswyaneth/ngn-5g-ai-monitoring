import json
import numpy as np
import pandas as pd
import joblib

# 1. load what we saved
xgb = joblib.load("models/saved/xgb.joblib")
ae = joblib.load("models/saved/autoencoder.joblib")
sc = joblib.load("models/saved/scaler.joblib")
meta = json.load(open("models/saved/meta.json"))

FEATURES = meta["features"]
THRESHOLD = meta["ae_threshold"]
print("loaded. threshold =", round(THRESHOLD, 4))

# 2. load ONE capture file to pretend it is live traffic
test_file = r"C:\Users\User\Documents\GitHub\ngn-5g-ai-monitoring\data\external\PFCP\PFCP Session Deletion DoS Attack\PFCP Session Deletion DoS Attack\20221310_PFCP_PFCP_Sess_Deletion_DoS_Test_07_4h\CiCFlowMeter Flows\120-sec-CSV\N4.csv"
df = pd.read_csv(test_file, low_memory=False)
print("flows to check:", len(df))

# 3. build the feature table in EXACTLY the saved order
X = df.reindex(columns=FEATURES)
X = X.replace([np.inf, -np.inf], np.nan).fillna(0)

# 4. run both detectors
xgb_pred = xgb.predict(X)
xgb_prob = xgb.predict_proba(X)[:, 1]        # confidence of "attack"

A = np.clip(sc.transform(np.log1p(np.abs(X))), -8, 8)
ae_err = ((ae.predict(A) - A) ** 2).mean(1)

print("xgb flagged:", xgb_pred.sum())
print("ae flagged :", (ae_err > THRESHOLD).sum())
print("real attacks:", (df["Label"] == "Malicious").sum())

# 5. explanations for each detection type
INFO = {
  "PFCP DoS attack": {
    "explanation": "A node is sending a high rate of PFCP session-control messages "
                   "to the UPF over the N4 interface. This matches a known "
                   "denial-of-service pattern in which a rogue SMF floods the UPF.",
    "action": "Verify SMF identity on N4, apply PFCP rate limiting, "
              "and inspect UPF session table growth."
  },
  "Unknown anomaly": {
    "explanation": "Traffic statistics deviate from the learned normal profile, "
                   "but do not match any known attack signature.",
    "action": "Manual investigation recommended: compare with the baseline "
              "traffic profile for this interface."
  }
}

alerts = []
for i in range(len(df)):
    if xgb_pred[i]:
        kind, conf, det = "PFCP DoS attack", float(xgb_prob[i]), "supervised"
    elif ae_err[i] > THRESHOLD:
        kind, conf, det = "Unknown anomaly", float(ae_err[i] / THRESHOLD), "anomaly"
    else:
        continue                       # no alert for this flow

    alerts.append({
        "time": str(df["Timestamp"].iloc[i]) if "Timestamp" in df else str(i),
        "interface": "N4",
        "detector": det,
        "type": kind,
        "confidence": round(conf, 3),
        "explanation": INFO[kind]["explanation"],
        "action": INFO[kind]["action"]
    })

with open("results/alerts.json", "w") as f:
    json.dump(alerts, f, indent=2)

print("alerts created:", len(alerts))
print(json.dumps(alerts[0], indent=2))     # show the first one