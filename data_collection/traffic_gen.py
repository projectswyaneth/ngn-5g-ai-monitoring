"""Makes the software phone behave like a real user (normal traffic).

Before running, put test files in the web server folder (~/www):
    page.html (small), file50MB.bin (e.g. `head -c 50M /dev/urandom > file50MB.bin`), video.mp4 (any video)

Usage: python3 traffic_gen.py [minutes]
"""
import random
import sys
import time

from common import GATEWAY, SERVER, WEB, in_ue

ACTIVITIES = {
    "browse":   ["curl", "-s", f"{WEB}/page.html", "-o", "/dev/null"],
    "download": ["wget", "-q", f"{WEB}/file50MB.bin", "-O", "/dev/null"],
    "video":    ["curl", "-s", "--limit-rate", "600k", f"{WEB}/video.mp4", "-o", "/dev/null"],
    "speedtest": ["iperf3", "-c", SERVER, "-t", "20"],
    "keepalive": ["ping", "-c", "10", "-i", "2", GATEWAY],
}
WEIGHTS = {"browse": 5, "download": 1, "video": 2, "speedtest": 1, "keepalive": 2}


def run(minutes=None):
    end = time.time() + minutes * 60 if minutes else float("inf")
    names, weights = list(WEIGHTS), list(WEIGHTS.values())
    while time.time() < end:
        if random.random() < 0.2:
            time.sleep(random.randint(30, 120))             # idle, phone in pocket
            continue
        name = random.choices(names, weights)[0]
        print(time.strftime("%H:%M:%S"), name, flush=True)
        in_ue(ACTIVITIES[name], timeout=300)
        time.sleep(random.uniform(1, 15))


if __name__ == "__main__":
    run(float(sys.argv[1]) if len(sys.argv) > 1 else None)
