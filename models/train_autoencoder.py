"""Model 2: autoencoder anomaly detector (+ Isolation Forest baseline).

Trained ONLY on normal rows. A row it cannot rebuild well (high error) is an anomaly.

Usage:
    python models/train_autoencoder.py data/processed/cgad_clean.parquet --normal BENIGN --name cgad
Optional "unknown problem" test: the model never sees any problem class during training anyway,
so every non-normal class in the test set is unknown to it.
"""
import argparse
import json
import os

import joblib
import numpy as np
import pandas as pd
import torch
from sklearn.ensemble import IsolationForest
from sklearn.metrics import f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from torch import nn


class AE(nn.Module):
    def __init__(self, d):
        super().__init__()
        h = max(8, d // 2); z = max(4, d // 6)
        self.enc = nn.Sequential(nn.Linear(d, h), nn.ReLU(), nn.Linear(h, z), nn.ReLU())
        self.dec = nn.Sequential(nn.Linear(z, h), nn.ReLU(), nn.Linear(h, d))

    def forward(self, x):
        return self.dec(self.enc(x))


def scores(model, X):
    with torch.no_grad():
        return ((model(X) - X) ** 2).mean(1).cpu().numpy()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data"); ap.add_argument("--normal", default="normal")
    ap.add_argument("--name", default="run"); ap.add_argument("--epochs", type=int, default=30)
    ap.add_argument("--max-rows", type=int, default=200000)
    a = ap.parse_args()
    os.makedirs("results", exist_ok=True); os.makedirs("models/saved", exist_ok=True)
    df = pd.read_parquet(a.data) if a.data.endswith(".parquet") else pd.read_csv(a.data)
    if len(df) > a.max_rows:
        df = df.sample(a.max_rows, random_state=0)
    feats = [c for c in df.columns if c not in ("label", "group")]
    normal = df[df.label == a.normal]
    if normal.empty:
        raise SystemExit(f"No rows with label '{a.normal}'. Labels: {df.label.unique()[:10]}")
    n_tr, n_te = train_test_split(normal, test_size=0.3, random_state=0)
    test = pd.concat([n_te, df[df.label != a.normal]])
    y_true = (test.label != a.normal).astype(int).values

    sc = StandardScaler().fit(n_tr[feats].values)
    to_t = lambda x: torch.tensor(np.clip(sc.transform(x), -10, 10), dtype=torch.float32)
    Xtr, Xte = to_t(n_tr[feats].values), to_t(test[feats].values)

    torch.manual_seed(0)
    model = AE(len(feats)); opt = torch.optim.Adam(model.parameters(), lr=1e-3)
    loader = torch.utils.data.DataLoader(Xtr, batch_size=256, shuffle=True)
    for ep in range(a.epochs):
        tot = 0
        for xb in loader:
            opt.zero_grad(); loss = ((model(xb) - xb) ** 2).mean(); loss.backward(); opt.step()
            tot += loss.item() * len(xb)
        if ep % 5 == 0 or ep == a.epochs - 1:
            print(f"epoch {ep:3d} loss {tot / len(Xtr):.4f}")

    thr = float(np.percentile(scores(model, Xtr), 99))     # 1% false alarms on normal training data
    pred_ae = (scores(model, Xte) > thr).astype(int)
    iso = IsolationForest(n_estimators=200, contamination=0.01, random_state=0).fit(Xtr.numpy())
    pred_if = (iso.predict(Xte.numpy()) == -1).astype(int)

    res = {}
    for name, p in [("autoencoder", pred_ae), ("isolation_forest", pred_if)]:
        per_class = {lab: round(float(p[(test.label == lab).values].mean()), 4)
                     for lab in test.label.unique()}
        res[name] = {"precision": round(precision_score(y_true, p, zero_division=0), 4),
                     "recall": round(recall_score(y_true, p, zero_division=0), 4),
                     "f1": round(f1_score(y_true, p, zero_division=0), 4),
                     "flagged_rate_per_class": per_class}
    print(json.dumps(res, indent=2))
    json.dump(res, open(f"results/{a.name}_anomaly_summary.json", "w"), indent=2)
    torch.save(model.state_dict(), f"models/saved/{a.name}_autoencoder.pt")
    joblib.dump({"scaler": sc, "features": feats, "threshold": thr}, f"models/saved/{a.name}_autoencoder_meta.joblib")


if __name__ == "__main__":
    main()
