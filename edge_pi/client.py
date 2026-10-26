"""Sends rows to the Raspberry Pi every few seconds and prints predictions + timing.

Usage: python edge_pi/client.py http://<pi-ip>:5000 data/processed/cgad_clean.parquet [batch] [delay_s]
"""
import sys
import time

import pandas as pd
import requests

url, path = sys.argv[1], sys.argv[2]
batch = int(sys.argv[3]) if len(sys.argv) > 3 else 50
delay = float(sys.argv[4]) if len(sys.argv) > 4 else 2
df = pd.read_parquet(path) if path.endswith(".parquet") else pd.read_csv(path)
feats = [c for c in df.columns if c not in ("label", "group")]

for start in range(0, len(df), batch):
    part = df.iloc[start:start + batch]
    t0 = time.perf_counter()
    r = requests.post(f"{url}/predict", json={"rows": part[feats].to_dict("records")}, timeout=30).json()
    total = 1000 * (time.perf_counter() - t0)
    correct = sum(p["label"] == t for p, t in zip(r["predictions"], part["label"]))
    print(f"rows {start}-{start + len(part)}: {correct}/{len(part)} correct | "
          f"Pi inference {r['inference_ms']:.1f} ms | round trip {total:.1f} ms")
    time.sleep(delay)
