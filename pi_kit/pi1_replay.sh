#!/bin/bash
# Raspberry Pi #1 -- TRAFFIC NODE
#
# Replays a recorded 5G core capture onto the Ethernet link so that Pi #2 can
# detect it live. The capture is a public research dataset; this script only
# plays back packets that were recorded in 2022 on someone else's test network.
#
# IMPORTANT: this cable must connect ONLY the two Raspberry Pis. Never plug it
# into the university network, your home router, or any other equipment.
#
# Usage:
#   ./pi1_replay.sh captures/UPF.pcap          # original speed
#   ./pi1_replay.sh captures/UPF.pcap 10       # 10x faster
#   ./pi1_replay.sh captures/UPF.pcap 10 loop  # 10x, repeating forever

set -e

PCAP="$1"
SPEED="${2:-1}"
LOOP="${3:-once}"
IFACE="${IFACE:-eth0}"

if [ -z "$PCAP" ]; then
  echo "usage: $0 <file.pcap> [speed] [loop]"
  exit 1
fi

if [ ! -f "$PCAP" ]; then
  echo "No such capture file: $PCAP"
  exit 1
fi

# safety check: refuse to transmit if this interface has a gateway configured,
# which would mean it is attached to a real network rather than the test cable
if ip route show dev "$IFACE" | grep -q default; then
  echo "REFUSING: $IFACE has a default gateway, so it looks like a real network."
  echo "Connect the two Pis directly with their own cable and try again."
  exit 1
fi

echo "interface : $IFACE"
echo "capture   : $PCAP"
echo "speed     : ${SPEED}x"
echo "mode      : $LOOP"
echo

if [ "$LOOP" = "loop" ]; then
  sudo tcpreplay --intf1="$IFACE" --multiplier="$SPEED" --loop=0 "$PCAP"
else
  sudo tcpreplay --intf1="$IFACE" --multiplier="$SPEED" "$PCAP"
fi
