"""Event diary: writes timestamp,event,label rows used later for labelling.

Usage:
    python3 diary.py data/raw/S01/diary.csv start overload
    python3 diary.py data/raw/S01/diary.csv end overload
"""
import csv
import sys
import time


def write(path, event, label):
    with open(path, "a", newline="") as f:
        csv.writer(f).writerow([f"{time.time():.3f}", event, label])


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[2] not in ("start", "end"):
        sys.exit(__doc__)
    write(sys.argv[1], sys.argv[2], sys.argv[3])
