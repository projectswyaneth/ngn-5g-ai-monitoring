"""Runs one complete recording session automatically.

- starts packet captures, log capture and the KPI sampler
- runs normal traffic the whole time
- injects each fault once, in random order, for 2–5 minutes, writing the diary
- stops everything and leaves all files in data/raw/<session>/

Usage (from the repo root, inside WSL/Ubuntu):
    python3 data_collection/session_runner.py S01 --minutes 35 --bridge br-xxxx

Note: after a core_restart the phone may need restarting (srsUE); if so,
restart it by hand and write a note in data/README.md.
"""
import argparse
import os
import random
import subprocess
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(__file__))
import diary                      # noqa: E402
import traffic_gen                # noqa: E402
from common import CORE_CONTAINER, UE_IF, UE_NS  # noqa: E402
from faults import FAULTS         # noqa: E402


def start(cmd, outfile=None):
    out = open(outfile, "w") if outfile else subprocess.DEVNULL
    return subprocess.Popen(cmd, stdout=out, stderr=subprocess.STDOUT)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("session")
    ap.add_argument("--minutes", type=float, default=35)
    ap.add_argument("--bridge", required=True, help="Docker bridge with 10.53.1.1 (see: ip a)")
    ap.add_argument("--faults", default=",".join(FAULTS), help="comma list of faults to inject")
    a = ap.parse_args()

    folder = os.path.join("data", "raw", a.session)
    os.makedirs(folder, exist_ok=True)
    dpath = os.path.join(folder, "diary.csv")
    here = os.path.dirname(__file__)

    procs = [
        start(["sudo", "ip", "netns", "exec", UE_NS, "tcpdump", "-i", UE_IF, "-w",
               os.path.join(folder, "ue.pcap")]),
        start(["sudo", "tcpdump", "-i", a.bridge, "-w", os.path.join(folder, "core.pcap")]),
        start(["sudo", "docker", "logs", "-f", "--since", "1s", CORE_CONTAINER],
              os.path.join(folder, "core.log")),
        start([sys.executable, os.path.join(here, "sampler.py"), os.path.join(folder, "kpi.csv")]),
    ]
    diary.write(dpath, "start", "session")
    threading.Thread(target=traffic_gen.run, args=(a.minutes,), daemon=True).start()

    faults = [f for f in a.faults.split(",") if f in FAULTS]
    random.shuffle(faults)
    total = a.minutes * 60
    slot = total / (len(faults) + 1)
    t_start = time.time()
    try:
        for i, name in enumerate(faults):
            wait = t_start + slot * (i + 0.5) + random.uniform(0, slot * 0.3) - time.time()
            time.sleep(max(0, wait))
            dur = random.randint(120, 300)
            print(time.strftime("%H:%M:%S"), "START", name, f"{dur}s", flush=True)
            diary.write(dpath, "start", name)
            FAULTS[name][0]()
            time.sleep(dur)
            FAULTS[name][1]()
            diary.write(dpath, "end", name)
            print(time.strftime("%H:%M:%S"), "END", name, flush=True)
        time.sleep(max(0, t_start + total - time.time()))
    except KeyboardInterrupt:
        print("stopping early")
    finally:
        diary.write(dpath, "end", "session")
        for p in procs:
            p.terminate()
        subprocess.run(["sudo", "pkill", "-f", "tcpdump -i"])
        print("Session saved in", folder)


if __name__ == "__main__":
    main()
