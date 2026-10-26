"""Records per-second KPIs of the phone: ping RTT and rx/tx byte counters.

Usage: python3 sampler.py data/raw/S01/kpi.csv
Stop with Ctrl+C.
"""
import csv
import re
import sys
import time

from common import GATEWAY, UE_IF, in_ue


def sample():
    p = in_ue(["ping", "-c", "1", "-W", "1", GATEWAY]).stdout
    m = re.search(r"time=([\d.]+)", p)
    rtt = float(m.group(1)) if m else -1.0          # -1 = no reply
    base = f"/sys/class/net/{UE_IF}/statistics/"
    out = in_ue(["cat", base + "rx_bytes", base + "tx_bytes"]).stdout.split()
    rx, tx = (int(out[0]), int(out[1])) if len(out) == 2 else (-1, -1)
    return rtt, rx, tx


def main(path):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["time", "rtt_ms", "rx_bytes", "tx_bytes"])
        while True:
            t0 = time.time()
            w.writerow([f"{t0:.3f}", *sample()])
            f.flush()
            time.sleep(max(0, 1 - (time.time() - t0)))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    try:
        main(sys.argv[1])
    except KeyboardInterrupt:
        pass
