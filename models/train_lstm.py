"""Model 3: LSTM on per-second time series (our own sessions).

Input: one or more CSVs from preprocessing/make_timeseries.py.
Each 30-second window (step 5 s) gets the label of its last second.
Test sessions are whole sessions never seen in training.

Usage:
    python models/train_lstm.py data/processed/S*_timeseries.csv --test-sessions S16 S17 S18
"""
import argparse
import glob
import json
import os

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import classification_report
from sklearn.preprocessing import LabelEncoder, StandardScaler
from torch import nn

FEATS = ["rtt_ms", "rtt_mean5", "rtt_jitter5", "ping_lost", "rx_bps", "tx_bps",
         "error", "reject", "fail", "release", "restart", "registration"]


def windows(df, feats, win, step):
    X, y = [], []
    v, lab = df[feats].values, df["label"].values
    for end in range(win, len(df) + 1, step):
        X.append(v[end - win:end]); y.append(lab[end - 1])
    return X, y


class Net(nn.Module):
    def __init__(self, d, k):
        super().__init__()
        self.lstm = nn.LSTM(d, 64, batch_first=True)
        self.head = nn.Linear(64, k)

    def forward(self, x):
        _, (h, _) = self.lstm(x)
        return self.head(h[-1])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+"); ap.add_argument("--test-sessions", nargs="+", required=True)
    ap.add_argument("--win", type=int, default=30); ap.add_argument("--step", type=int, default=5)
    ap.add_argument("--epochs", type=int, default=25)
    a = ap.parse_args()
    files = [f for p in a.files for f in glob.glob(p)]
    data = pd.concat([pd.read_csv(f) for f in files])
    feats = [f for f in FEATS if f in data.columns]
    sc = StandardScaler().fit(data[~data.session.isin(a.test_sessions)][feats])
    data[feats] = sc.transform(data[feats])
    enc = LabelEncoder().fit(data.label)

    Xtr, ytr, Xte, yte = [], [], [], []
    for s, g in data.groupby("session"):
        X, y = windows(g.sort_values("sec"), feats, a.win, a.step)
        (Xte if s in a.test_sessions else Xtr).extend(X)
        (yte if s in a.test_sessions else ytr).extend(y)
    Xtr, Xte = torch.tensor(np.array(Xtr), dtype=torch.float32), torch.tensor(np.array(Xte), dtype=torch.float32)
    ytr, yte = torch.tensor(enc.transform(ytr)), enc.transform(yte)
    counts = np.bincount(ytr.numpy(), minlength=len(enc.classes_))
    weight = torch.tensor(len(ytr) / (len(counts) * np.maximum(counts, 1)), dtype=torch.float32)

    torch.manual_seed(0)
    net = Net(len(feats), len(enc.classes_)); opt = torch.optim.Adam(net.parameters(), lr=1e-3)
    lossf = nn.CrossEntropyLoss(weight=weight)
    loader = torch.utils.data.DataLoader(list(zip(Xtr, ytr)), batch_size=64, shuffle=True)
    for ep in range(a.epochs):
        for xb, yb in loader:
            opt.zero_grad(); lossf(net(xb), yb).backward(); opt.step()
    with torch.no_grad():
        pred = net(Xte).argmax(1).numpy()
    present = np.unique(np.concatenate([yte, pred]))
    rep = classification_report(yte, pred, labels=present, target_names=enc.classes_[present], zero_division=0)
    print(rep)
    os.makedirs("results", exist_ok=True); os.makedirs("models/saved", exist_ok=True)
    open("results/own_lstm_report.txt", "w").write(rep)
    torch.save({"state": net.state_dict(), "features": feats, "classes": list(enc.classes_),
                "scaler_mean": sc.mean_.tolist(), "scaler_scale": sc.scale_.tolist()},
               "models/saved/own_lstm.pt")
    json.dump({"train_windows": len(ytr), "test_windows": len(yte)}, open("results/own_lstm_summary.json", "w"))


if __name__ == "__main__":
    main()
