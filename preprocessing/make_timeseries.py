"""Builds a per-second time series for one of our own sessions (input for the LSTM).

Joins kpi.csv (ping RTT, rx/tx bytes) with counts of important words in core.log,
and labels every second from the diary.

Usage:
    python preprocessing/make_timeseries.py data/raw/S01 data/processed/S01_timeseries.csv
"""
import os
import re
import sys

from datetime import datetime

import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from label_flows import label_times, periods_from_diary  # noqa: E402

WORDS = ["error", "reject", "fail", "release", "restart", "registration"]
TS = re.compile(r"(\d{2}/\d{2} \d{2}:\d{2}:\d{2}|\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2})")


def log_counts(path, year):
    """Counts keyword lines per second in an Open5GS-style log (timestamp at line start)."""
    rows = []
    if not os.path.exists(path):
        return pd.DataFrame(columns=["sec"] + WORDS)
    with open(path, errors="ignore") as f:
        for line in f:
            m = TS.search(line[:40])
            if not m:
                continue
            s = m.group(1)
            fmt = "%Y/%m/%d %H:%M:%S" if "/" in s[:5] else "%Y-%m-%d %H:%M:%S"
            if "/" in s[:5]:
                s = f"{year}/{s}"
            try:
                t = datetime.strptime(s.replace("T", " "), fmt).timestamp()  # local time, same as kpi.csv
            except ValueError:
                continue
            low = line.lower()
            rows.append({"sec": int(t), **{w: int(w in low) for w in WORDS}})
    if not rows:
        return pd.DataFrame(columns=["sec"] + WORDS)
    return pd.DataFrame(rows).groupby("sec").sum().reset_index()


def build(folder):
    k = pd.read_csv(os.path.join(folder, "kpi.csv"))
    k["sec"] = k.time.astype(float).astype(int)
    k = k.groupby("sec").last().reset_index()
    k["rx_bps"] = k.rx_bytes.diff().clip(lower=0) * 8
    k["tx_bps"] = k.tx_bytes.diff().clip(lower=0) * 8
    k["ping_lost"] = (k.rtt_ms < 0).astype(int)
    k["rtt_ms"] = k.rtt_ms.where(k.rtt_ms >= 0)
    k["rtt_mean5"] = k.rtt_ms.rolling(5, min_periods=1).mean()
    k["rtt_jitter5"] = k.rtt_ms.rolling(5, min_periods=2).std()
    year = pd.Timestamp(k.time.iloc[0], unit="s").year
    logs = log_counts(os.path.join(folder, "core.log"), year)
    ts = k.merge(logs, on="sec", how="left").fillna({w: 0 for w in WORDS})
    ts = ts.fillna(0)
    labels, _ = label_times(ts.sec.astype(float), periods_from_diary(os.path.join(folder, "diary.csv")))
    ts["label"] = labels
    ts["session"] = os.path.basename(os.path.normpath(folder))
    return ts.drop(columns=["time", "rx_bytes", "tx_bytes"])


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    out = build(sys.argv[1])
    out.to_csv(sys.argv[2], index=False)
    print(f"{sys.argv[2]}: {len(out)} seconds")
    print(out.label.value_counts().to_string())
