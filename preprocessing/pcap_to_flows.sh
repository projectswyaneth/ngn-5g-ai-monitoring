#!/usr/bin/env bash
# Raw packets -> flows (one row per conversation) using Argus.
# Install once:  sudo apt install -y argus-server argus-client
# Usage:         bash preprocessing/pcap_to_flows.sh data/raw/S01/ue.pcap data/processed/S01_flows.csv
set -euo pipefail
IN="$1"; OUT="$2"
TMP="${OUT%.csv}.argus"
mkdir -p "$(dirname "$OUT")"
argus -r "$IN" -w "$TMP"
ra -r "$TMP" -u -n -c , \
   -s stime ltime saddr sport daddr dport proto state dur \
      spkts dpkts sbytes dbytes rate srate drate > "$OUT"
rm -f "$TMP"
echo "Wrote $(($(wc -l < "$OUT") - 1)) flows to $OUT"
