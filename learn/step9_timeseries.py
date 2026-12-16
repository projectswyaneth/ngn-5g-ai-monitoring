import collections, glob, os, time
import dpkt, numpy as np, pandas as pd

ROOT = r"C:\Users\User\Documents\GitHub\ngn-5g-ai-monitoring\data\external\PFCP"
OUT = "learn"
UTC_OFFSET = 3 * 3600      # pcap is UTC, the CSVs are UTC+3
PFCP_PORT = 8805

CAPTURES = [
    ("establishment", r"PFCP Session Establishment DoS Attack", None),
    ("deletion",      r"PFCP Session Deletion DoS Attack",      None),
    ("mod_drop",      r"PFCP Session Modification DoS Attack",  "DROP"),
    ("mod_dupl",      r"PFCP Session Modification DoS Attack",  "DUPL"),
]

def count_per_second(pcap_path):
    per_sec = collections.defaultdict(lambda: [0, 0, 0])
    with open(pcap_path, "rb") as f:
        try:
            reader = dpkt.pcapng.Reader(f)
        except Exception:
            f.seek(0); reader = dpkt.pcap.Reader(f)
        for ts, buf in reader:
            row = per_sec[int(ts)]
            row[0] += 1
            row[1] += len(buf)
            try:
                udp = dpkt.ethernet.Ethernet(buf).data.data
                if udp.sport == PFCP_PORT or udp.dport == PFCP_PORT:
                    row[2] += 1
            except Exception:
                pass
    return per_sec

def attack_seconds(csv_path):
    df = pd.read_csv(csv_path, low_memory=False)
    df["ts"] = pd.to_datetime(df["Timestamp"], format="%d/%m/%Y %I:%M:%S %p", errors="coerce")
    df = df.dropna(subset=["ts"])
    bad = set()
    for t, label in zip(df["ts"], df["Label"]):
        if label == "Malicious":
            start = int(t.timestamp()) - UTC_OFFSET
            bad.update(range(start, start + 15))
    return bad

os.makedirs(OUT, exist_ok=True)
for name, folder, marker in CAPTURES:
    pcaps = glob.glob(os.path.join(ROOT, folder, "*", "*", "PCAP Files", "UPF.pcap"))
    csvs  = glob.glob(os.path.join(ROOT, folder, "*", "*", "*", "15-sec-CSV", "UPF.csv"))
    if marker:
        pcaps = [p for p in pcaps if marker in p]
        csvs  = [c for c in csvs if marker in c]
    if not pcaps or not csvs:
        print(f"{name}: files not found, skipping"); continue

    t0 = time.time()
    per_sec = count_per_second(pcaps[0])
    bad = attack_seconds(csvs[0])

    secs = sorted(per_sec)
    ts = pd.DataFrame({
        "sec":   secs,
        "pkts":  [per_sec[s][0] for s in secs],
        "bytes": [per_sec[s][1] for s in secs],
        "pfcp":  [per_sec[s][2] for s in secs],
    })
    ts["label"] = [1 if s in bad else 0 for s in ts["sec"]]
    ts.to_csv(os.path.join(OUT, f"ts_{name}.csv"), index=False)

    norm, atk = ts[ts.label == 0], ts[ts.label == 1]
    print(f"{name:14} {len(ts):6} s  attack {100*ts.label.mean():5.1f}%  "
          f"normal {norm.pkts.mean():5.1f} pkt/s  attack {atk.pkts.mean():5.1f} pkt/s  "
          f"({time.time()-t0:.0f}s)")

print("\nWritten to learn/ts_*.csv")