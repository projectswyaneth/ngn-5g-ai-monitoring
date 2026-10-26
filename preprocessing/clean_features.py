"""Cleans a labelled flow table so it is ready for training.

Works for 5G-CGAD / 5G-NIDD CSVs and for our own labelled flows.

Usage:
    python preprocessing/clean_features.py <in.csv> <out.parquet> --label-col label [--group-col session]

What it does:
  1. finds the label column (case-insensitive)
  2. drops identifier columns (IPs, ports, flow IDs, timestamps) - the model must learn behaviour, not addresses
  3. replaces +/-inf with NaN, then fills NaN with 0
  4. removes duplicate rows and constant columns
  5. one-hot encodes text columns (e.g. protocol, state)
  6. adds a few ratio features
"""
import argparse
import re

import numpy as np
import pandas as pd

ID_PATTERNS = [r"ip$", r"^src", r"^dst", r"addr", r"port", r"flow.?id", r"timestamp",
               r"^stime$", r"^ltime$", r"starttime", r"lasttime", r"^time$", r"mac"]
KEEP_EVEN_IF_MATCH = {"srcbytes", "dstbytes", "sbytes", "dbytes", "spkts", "dpkts",
                      "srate", "drate", "srcpkts", "dstpkts"}


def find_col(df, name):
    for c in df.columns:
        if c.strip().lower() == name.lower():
            return c
    raise SystemExit(f"Column '{name}' not found. Columns: {list(df.columns)[:30]} ...")


def is_identifier(col):
    c = re.sub(r"[\s_]", "", col.strip().lower())
    if c in KEEP_EVEN_IF_MATCH:
        return False
    return any(re.search(p, c) for p in ID_PATTERNS)


def clean(df, label_col, group_col=None):
    label_col = find_col(df, label_col)
    y = df[label_col].astype(str).str.strip()
    groups = df[find_col(df, group_col)] if group_col else None
    X = df.drop(columns=[label_col] + ([groups.name] if groups is not None else []))
    dropped = [c for c in X.columns if is_identifier(c)]
    X = X.drop(columns=dropped)

    text_cols = [c for c in X.columns if X[c].dtype == object]
    for c in text_cols:                       # numbers stored as text -> numbers
        conv = pd.to_numeric(X[c], errors="coerce")
        if conv.notna().mean() > 0.95:
            X[c] = conv
    text_cols = [c for c in X.columns if X[c].dtype == object]
    X = pd.get_dummies(X, columns=text_cols, dummy_na=False, dtype=np.uint8)

    X = X.replace([np.inf, -np.inf], np.nan).fillna(0)
    const = [c for c in X.columns if X[c].nunique() <= 1]
    X = X.drop(columns=const)

    lower = {c.lower(): c for c in X.columns}
    for a, b, name in [("sbytes", "spkts", "bytes_per_pkt_src"), ("dbytes", "dpkts", "bytes_per_pkt_dst")]:
        if a in lower and b in lower:
            X[name] = X[lower[a]] / X[lower[b]].replace(0, np.nan)
    X = X.replace([np.inf, -np.inf], np.nan).fillna(0)

    out = X.copy()
    out["label"] = y.values
    if groups is not None:
        out["group"] = groups.values
    n0 = len(out)
    out = out.drop_duplicates()
    report = {"rows_in": n0, "rows_out": len(out), "dropped_identifiers": dropped,
              "dropped_constant": const, "one_hot": text_cols}
    return out, report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inp"); ap.add_argument("out")
    ap.add_argument("--label-col", default="label")
    ap.add_argument("--group-col", default=None, help="session/file column used for splitting")
    a = ap.parse_args()
    df = pd.read_csv(a.inp, low_memory=False)
    df.columns = [c.strip() for c in df.columns]
    out, rep = clean(df, a.label_col, a.group_col)
    out.to_parquet(a.out, index=False)
    for k, v in rep.items():
        print(f"{k}: {v}")
    print(out.label.value_counts().to_string())


if __name__ == "__main__":
    main()
