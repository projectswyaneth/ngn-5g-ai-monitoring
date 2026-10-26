#!/usr/bin/env bash
# Prints the commands to start our software 5G network, in the correct order.
# Run each block in its own terminal. Edit these paths first:
SRSRAN_PROJECT=~/srsRAN_Project
SRSRAN_4G=~/srsRAN_4G
CONFIGS=$(cd "$(dirname "$0")" && pwd)/configs

cat <<EOF
=== Terminal 1: 5G core (Open5GS in Docker) ===
cd $SRSRAN_PROJECT/docker && sudo docker compose up --build 5gc

=== Terminal 2: base station (gNB) – start when the core is ready ===
cd $SRSRAN_PROJECT/build/apps/gnb && sudo ./gnb -c $CONFIGS/gnb_zmq.yaml

=== Terminal 3: phone (srsUE) – start when the gNB says it connected to the AMF ===
sudo ip netns add ue1 2>/dev/null || true
cd $SRSRAN_4G/build/srsue/src && sudo ./srsue $CONFIGS/ue_zmq.conf

=== Terminal 4: routes + test (after "PDU Session Establishment successful") ===
sudo ip ro add 10.45.0.0/16 via 10.53.1.2
sudo ip netns exec ue1 ip route add default via 10.45.1.1 dev tun_srsue
sudo ip netns exec ue1 ping -c 5 10.45.1.1

=== Terminal 5: server the phone talks to ===
iperf3 -s -i 1 &
mkdir -p ~/www && cd ~/www && python3 -m http.server 8080
EOF
