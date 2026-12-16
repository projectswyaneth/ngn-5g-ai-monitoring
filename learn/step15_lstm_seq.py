"""
Step 15 -- sequence LSTM over flow features.

Step 10 fed an LSTM one number per second (the packet rate) and it failed,
because three of the four attacks barely change the packet rate.

This step feeds an LSTM the thing the attack DOES disturb: the full flow-feature
vector, several windows in a row, in time order. The question:

    Does a model that sees how the flow evolves over time beat XGBoost,
    which scores each window on its own with no memory?

Fair head-to-head, same data, same split:
    LSTM      reads a sequence of L consecutive windows  -> predicts the label
    XGBoost   reads only the LAST window of that sequence -> predicts the label

Number to beat: XGBoost single-window on the 15 s set.
"""
import os
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from sklearn.metrics import f1_score, classification_report, confusion_matrix
from sklearn.preprocessing import LabelEncoder, StandardScaler
from xgboost import XGBClassifier

torch.manual_seed(0)
np.random.seed(0)

BASE = r"C:\Users\User\Documents\GitHub\ngn-5g-ai-monitoring\data\external\PFCP"
TCPIP = os.path.join(BASE, "Balanced TCP-IP Layer", "Balanced TCP-IP Layer")
SEQ_LEN = 4                      # how many windows the LSTM sees before deciding

# columns that say WHO is talking, not HOW -- dropped, same as step 3
ID = ["Flow ID", "Src IP", "Dst IP", "Src Port", "Dst Port", "Protocol", "Timestamp"]


def load(split):
    df = pd.read_csv(os.path.join(TCPIP, "15-sec-CSV", split, f"{split}_15s.csv"))
    df.columns = [c.strip() for c in df.columns]
    return df


def clean_features(df, feat_cols):
    X = df[feat_cols].apply(pd.to_numeric, errors="coerce")
    return X.replace([np.inf, -np.inf], np.nan).fillna(0.0)


def make_sequences(df, feat_cols, scaler, le, seq_len):
    """Build (N, seq_len, n_features) sequences and their labels.

    Rows are grouped by Flow ID (one conversation) and sorted in time, so each
    sequence is the same flow evolving window by window. The label is the label
    of the LAST window -- what the detector would decide 'now'.
    """
    seqs, labels, last_windows = [], [], []
    # parse the timestamp so we can order windows within a flow
    df = df.copy()
    df["_t"] = pd.to_datetime(df["Timestamp"], errors="coerce")
    for _, g in df.groupby("Flow ID"):
        g = g.sort_values("_t")
        X = scaler.transform(clean_features(g, feat_cols).values)
        y = le.transform(g["Label"].values)
        if len(g) < seq_len:
            continue
        for i in range(seq_len, len(g) + 1):
            seqs.append(X[i - seq_len:i])
            labels.append(y[i - 1])          # label of the last window
            last_windows.append(X[i - 1])    # for the XGBoost baseline
    return (np.array(seqs, dtype=np.float32),
            np.array(labels),
            np.array(last_windows, dtype=np.float32))


class LSTMClassifier(nn.Module):
    def __init__(self, n_feat, n_class, hidden=64):
        super().__init__()
        self.lstm = nn.LSTM(n_feat, hidden, num_layers=1, batch_first=True)
        self.head = nn.Sequential(nn.Dropout(0.2), nn.Linear(hidden, n_class))

    def forward(self, x):
        out, _ = self.lstm(x)
        return self.head(out[:, -1, :])      # use the last time step


def main():
    print("=" * 66)
    print("STEP 15 -- SEQUENCE LSTM vs SINGLE-WINDOW XGBOOST (15 s windows)")
    print("=" * 66)

    tr, te = load("Training"), load("Testing")

    # behaviour features = everything except IDs, Label, and constant columns
    feat_cols = [c for c in tr.columns if c not in ID + ["Label"]]
    Xtr_all = clean_features(tr, feat_cols)
    const = [c for c in feat_cols if Xtr_all[c].nunique() == 1]
    feat_cols = [c for c in feat_cols if c not in const]
    print(f"\n{len(feat_cols)} behaviour features, sequence length {SEQ_LEN}")

    le = LabelEncoder().fit(pd.concat([tr["Label"], te["Label"]]))
    scaler = StandardScaler().fit(clean_features(tr, feat_cols).values)

    Xtr_seq, ytr, Xtr_last = make_sequences(tr, feat_cols, scaler, le, SEQ_LEN)
    Xte_seq, yte, Xte_last = make_sequences(te, feat_cols, scaler, le, SEQ_LEN)
    print(f"train sequences {Xtr_seq.shape}   test sequences {Xte_seq.shape}")

    if len(Xte_seq) == 0:
        print("\nNot enough windows per flow to build test sequences at this "
              "length. Lower SEQ_LEN and retry.")
        return

    # ---- baseline: XGBoost on the last window alone (no memory) -------------
    xgb = XGBClassifier(n_estimators=300, max_depth=6, learning_rate=0.1,
                        subsample=0.9, colsample_bytree=0.9,
                        random_state=0, eval_metric="mlogloss")
    xgb.fit(Xtr_last, ytr)
    xgb_pred = xgb.predict(Xte_last)
    xgb_f1 = f1_score(yte, xgb_pred, average="macro")

    # ---- the LSTM over the sequence ----------------------------------------
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    model = LSTMClassifier(len(feat_cols), len(le.classes_)).to(dev)
    opt = torch.optim.Adam(model.parameters(), lr=1e-3)
    lossf = nn.CrossEntropyLoss()

    Xtr_t = torch.tensor(Xtr_seq).to(dev)
    ytr_t = torch.tensor(ytr, dtype=torch.long).to(dev)
    Xte_t = torch.tensor(Xte_seq).to(dev)

    print("\ntraining LSTM ...")
    model.train()
    n, bs = len(Xtr_t), 128
    for epoch in range(25):
        perm = torch.randperm(n)
        total = 0.0
        for i in range(0, n, bs):
            idx = perm[i:i + bs]
            opt.zero_grad()
            loss = lossf(model(Xtr_t[idx]), ytr_t[idx])
            loss.backward()
            opt.step()
            total += loss.item() * len(idx)
        if (epoch + 1) % 5 == 0:
            print(f"  epoch {epoch+1:2d}  loss {total/n:.4f}")

    model.eval()
    with torch.no_grad():
        lstm_pred = model(Xte_t).argmax(1).cpu().numpy()
    lstm_f1 = f1_score(yte, lstm_pred, average="macro")

    # ---- results -----------------------------------------------------------
    print("\n" + "=" * 66)
    print("RESULTS -- macro F1 on the held-out test set")
    print("=" * 66)
    print(f"  XGBoost  (single window, no memory)   {xgb_f1:.3f}")
    print(f"  LSTM     (sequence of {SEQ_LEN} windows)      {lstm_f1:.3f}")
    print(f"  step 3 reference (single window)      0.867")
    delta = lstm_f1 - xgb_f1
    verdict = "LSTM wins" if delta > 0.005 else "XGBoost wins" if delta < -0.005 else "tie"
    print(f"\n  {verdict}  (LSTM {'+' if delta>=0 else ''}{delta:.3f} vs XGBoost here)")

    print("\n" + "=" * 66)
    print("CONFUSION MATRIX -- LSTM")
    print("=" * 66)
    names = list(le.classes_)
    cm = confusion_matrix(yte, lstm_pred)
    print("\n" + " " * 12 + "".join(f"{n[:9]:>11}" for n in names) + "   <- predicted")
    for i, nm in enumerate(names):
        print(f"{nm:<12}" + "".join(f"{v:>11}" for v in cm[i]))
    print("^ actual")
    print("\n" + classification_report(yte, lstm_pred,
          target_names=names, digits=3, zero_division=0))

    print("Done.")


if __name__ == "__main__":
    main()
