import json, os, warnings
import numpy as np, pandas as pd, torch, torch.nn as nn
from sklearn.metrics import recall_score

warnings.filterwarnings("ignore")
torch.manual_seed(0); np.random.seed(0)

WINDOW = 60
OUT = "learn"
CAPS = ["establishment", "deletion", "mod_drop", "mod_dupl"]

def load(name):
    d = pd.read_csv(os.path.join(OUT, f"ts_{name}.csv"))
    return np.c_[d.pkts.values, d.pfcp.values].astype(float), d.label.values

def calibrate(seq, label):
    quiet = seq[label == 0]
    if len(quiet) < 200:
        quiet = seq[:300]
    med = np.median(quiet, 0)
    iqr = (np.percentile(quiet, 75, 0) - np.percentile(quiet, 25, 0)) + 1e-6
    return (seq - med) / iqr

def normal_runs(seq, label, min_len):
    out, run = [], []
    for i in range(len(label)):
        if label[i] == 0:
            run.append(seq[i])
        else:
            if len(run) > min_len: out.append(np.array(run))
            run = []
    if len(run) > min_len: out.append(np.array(run))
    return out

def windows(seq):
    X = np.lib.stride_tricks.sliding_window_view(seq, (WINDOW, seq.shape[1]))
    return X.squeeze(1)[:-1], seq[WINDOW:]

def pack(runs):
    A, B = [], []
    for r in runs:
        if len(r) > WINDOW + 1:
            a, b = windows(r); A.append(a); B.append(b)
    return np.concatenate(A), np.concatenate(B)

class Forecaster(nn.Module):
    def __init__(self, n=2, hidden=32):
        super().__init__()
        self.lstm = nn.LSTM(n, hidden, batch_first=True)
        self.out = nn.Linear(hidden, n)
    def forward(self, x):
        h, _ = self.lstm(x)
        return self.out(h[:, -1])

def train(X, y, epochs=12):
    m = Forecaster(X.shape[2])
    opt = torch.optim.Adam(m.parameters(), 1e-3); lossf = nn.MSELoss()
    Xt = torch.tensor(X, dtype=torch.float32); yt = torch.tensor(y, dtype=torch.float32)
    dl = torch.utils.data.DataLoader(torch.utils.data.TensorDataset(Xt, yt),
                                     batch_size=256, shuffle=True)
    for _ in range(epochs):
        for xb, yb in dl:
            opt.zero_grad(); lossf(m(xb), yb).backward(); opt.step()
    return m

def error(m, X, y):
    with torch.no_grad():
        p = m(torch.tensor(X, dtype=torch.float32))
        return ((p - torch.tensor(y, dtype=torch.float32)) ** 2).mean(1).numpy()

def ma_error(X, y, k=10):
    return ((X[:, -k:, :].mean(1) - y) ** 2).mean(1)

print("\nE1  Is each attack visible in per-second rates at all?")
print(f"  {'capture':16}{'attack %':>10}{'normal':>10}{'attack':>10}{'ratio':>8}")
for name in CAPS:
    seq, lab = load(name)
    nm, am = seq[lab == 0, 0].mean(), seq[lab == 1, 0].mean()
    print(f"  {name:16}{100*lab.mean():9.1f}%{nm:10.1f}{am:10.1f}{am/nm:8.2f}")

def run(calibrated):
    data = {n: load(n) for n in CAPS}
    if calibrated:
        data = {n: (calibrate(s, l), l) for n, (s, l) in data.items()}
    X, y   = pack(normal_runs(*data["deletion"], WINDOW+20)
                  + normal_runs(*data["mod_drop"], WINDOW+20))
    Xh, yh = pack(normal_runs(*data["mod_dupl"], WINDOW+20))
    if not calibrated:
        mu = X.reshape(-1, X.shape[2]).mean(0)
        sd = X.reshape(-1, X.shape[2]).std(0) + 1e-6
        X, y, Xh, yh = (X-mu)/sd, (y-mu)/sd, (Xh-mu)/sd, (yh-mu)/sd
    m = train(X, y)
    thr = float(np.percentile(error(m, X, y), 99))
    seq, lab = data["establishment"]
    Xe, ye = windows(seq)
    if not calibrated:
        Xe, ye = (Xe-mu)/sd, (ye-mu)/sd
    le = lab[WINDOW:]
    tb = float(np.percentile(ma_error(X, y), 99))
    return {
        "lstm_recall":          round(float(recall_score(le, error(m, Xe, ye) > thr)), 3),
        "lstm_false_alarm":     round(float((error(m, Xh, yh) > thr).mean()), 3),
        "baseline_recall":      round(float(recall_score(le, ma_error(Xe, ye) > tb)), 3),
        "baseline_false_alarm": round(float((ma_error(Xh, yh) > tb).mean()), 3),
    }

summary = {}
print("\nE2  LSTM vs baseline, NO calibration")
print("    train on normal seconds of deletion + mod_drop")
print("    recall on the unseen Establishment flood, false alarms on unseen mod_dupl")
summary["E2_no_calibration"] = run(False)
for k, v in summary["E2_no_calibration"].items(): print(f"    {k:22} {v}")

print("\nE3  Same, WITH per-deployment calibration")
summary["E3_calibrated"] = run(True)
for k, v in summary["E3_calibrated"].items(): print(f"    {k:22} {v}")

json.dump(summary, open(os.path.join(OUT, "lstm_results.json"), "w"), indent=2)
print("\nSaved learn/lstm_results.json")