"""Adds labels to our own flows using the event diary.

Usage:
    python preprocessing/label_flows.py data/processed/S01_flows.csv data/raw/S01/diary.csv \
        data/processed/S01_flows_labelled.csv --session S01 --time-col StartTime --border 5
"""
import argparse

import pandas as pd


def periods_from_diary(path):
    d = pd.read_csv(path, names=["time", "event", "label"])
    d = d[d.label != "session"]
    out, open_ = [], {}
    for _, r in d.sort_values("time").iterrows():
        if r.event == "start":
            open_[r.label] = r.time
        elif r.event == "end" and r.label in open_:
            out.append((open_.pop(r.label), r.time, r.label))
    return out


def label_times(times, periods, border=0.0):
    """Return (labels, ambiguous) for an array of unix times."""
    labels = pd.Series("normal", index=times.index)
    ambiguous = pd.Series(False, index=times.index)
    for s, e, lab in periods:
        labels[(times >= s) & (times <= e)] = lab
        if border:
            near = ((times - s).abs() <= border) | ((times - e).abs() <= border)
            ambiguous |= near
    return labels, ambiguous


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("flows"); ap.add_argument("diary"); ap.add_argument("out")
    ap.add_argument("--session", required=True)
    ap.add_argument("--time-col", default="StartTime", help="flow start-time column (unix seconds)")
    ap.add_argument("--border", type=float, default=5.0, help="drop flows this close to a start/end")
    a = ap.parse_args()

    flows = pd.read_csv(a.flows)
    t = pd.to_numeric(flows[a.time_col], errors="coerce")
    labels, amb = label_times(t, periods_from_diary(a.diary), a.border)
    flows["label"], flows["session"] = labels, a.session
    before = len(flows)
    flows = flows[~amb]
    flows.to_csv(a.out, index=False)
    print(f"{a.out}: {len(flows)} rows ({before - len(flows)} border rows dropped)")
    print(flows.label.value_counts().to_string())


if __name__ == "__main__":
    main()
