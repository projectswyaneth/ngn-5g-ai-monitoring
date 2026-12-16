# 5G Edge Threat Sensor — Raspberry Pi setup

**Who this is for:** the two people setting up the Pis. You do not need to write any
code. Follow the steps and run the commands.

**Time needed:** about 1.5 hours total, and you can do it in short sessions.

**What you are building:** Pi #1 plays recorded 5G network traffic onto a cable. Pi #2
listens on that cable and runs two machine-learning detectors on its own processor to
spot the attack as it happens.

```
  Pi #1  ───── Ethernet cable ─────  Pi #2
  TRAFFIC NODE   (these two only)    EDGE SENSOR
  192.168.50.1                       192.168.50.2
```

---

## What you need

- 2 Raspberry Pi (3B+ or newer), with power supplies
- 2 microSD cards, 16 GB or larger
- **1 Ethernet cable** connecting the two Pis directly to each other
- Keyboard and monitor for each Pi, or SSH over Wi-Fi (easier)

> **Safety rule, no exceptions.** The Ethernet cable goes between the two Pis and
> nothing else. Never plug it into the university network, a router, or any other
> equipment. The replay script refuses to run if it detects a real network, but do not
> rely on that.

---

## Step 1 — Flash both SD cards (30 min)

1. Install **Raspberry Pi Imager** on a laptop: https://www.raspberrypi.com/software/
2. Choose **Raspberry Pi OS Lite (64-bit)**. Lite has no desktop, which is what we want.
3. Click the **gear icon** before writing, and set:
   - hostname: `pi-traffic` for the first card, `pi-sensor` for the second
   - enable SSH, with a username and password you will remember
   - your Wi-Fi name and password, so you can log in without a monitor
4. Write card 1, then repeat for card 2.
5. Put the cards in, power both Pis on, wait two minutes.
6. From your laptop:
   ```
   ssh pi@pi-traffic.local
   ssh pi@pi-sensor.local
   ```
   If `.local` does not work, find the IP addresses in your router's device list.

---

## Step 2 — Give the Pis fixed addresses on the cable (15 min)

The cable link needs its own addresses, separate from Wi-Fi.

**On Pi #1 (`pi-traffic`):**
```
sudo nmcli con add type ethernet ifname eth0 con-name link ip4 192.168.50.1/24
sudo nmcli con up link
```

**On Pi #2 (`pi-sensor`):**
```
sudo nmcli con add type ethernet ifname eth0 con-name link ip4 192.168.50.2/24
sudo nmcli con up link
```

Now plug the cable between the two Pis, and from Pi #1 run:
```
ping -c 3 192.168.50.2
```

You should see three replies. **If you see replies, the hardest part is done.**

If you get nothing: check both ends of the cable are clicked in, check the link lights on
the Pi sockets, and run `ip addr show eth0` on each Pi to confirm each has its address.

---

## Step 3 — Install the software (20 min)

**On Pi #1 (traffic node):**
```
sudo apt update
sudo apt install -y tcpreplay
```

**On Pi #2 (sensor):**
```
sudo apt update
sudo apt install -y python3-pip python3-numpy tcpdump
sudo pip3 install --break-system-packages scapy scikit-learn xgboost joblib paho-mqtt
```

The last command takes 10–20 minutes on a Pi. Let it run.

Check it worked:
```
python3 -c "import scapy, sklearn, xgboost, joblib; print('all good')"
```

---

## Step 4 — Copy the project files (10 min)

**On Pi #2**, copy in the whole `edge/` folder. From your laptop:
```
scp -r edge pi@pi-sensor.local:~/
```

It must contain: `pi2_sensor.py`, `edge_xgb.joblib`, `edge_ae.joblib`,
`edge_scaler.joblib`, `edge_meta.json`.

**On Pi #1**, copy in `pi1_replay.sh` and at least one `.pcap` capture file:
```
scp pi1_replay.sh pi@pi-traffic.local:~/
scp "UPF.pcap" pi@pi-traffic.local:~/captures/
chmod +x ~/pi1_replay.sh      # run this on the Pi
```

Yaneth will tell you which capture file to use. They are large (hundreds of MB), so
copying takes a while.

---

## Step 5 — First live test (10 min)

Open two SSH windows.

**Window A — start the sensor on Pi #2 first:**
```
cd ~/edge
sudo python3 pi2_sensor.py --iface eth0 --window 15
```
It should print the number of features and the threshold, then wait.

**Window B — start the traffic on Pi #1:**
```
./pi1_replay.sh captures/UPF.pcap 10
```

Within about 15 seconds, Window A should start printing lines like:

```
  ALERT 14:32:11  supervised  PFCP DoS attack   10.10.0.5:8805 -> 10.10.0.9:8805  conf 0.97
[window] 23 flows scored in 41.2 ms (1.79 ms/flow) | packets 8422 | alerts 11
```

**If you see that, the system works.** Take a photo or a video, you will need it for the
report.

Press **Ctrl+C** on the sensor to stop. It prints a summary — packets per second,
inference time per flow, memory used. **Copy that summary into a text file and keep it.
Those are the measurement results for the report.**

---

## Step 6 — Collect the measurements (30 min, do this once it all works)

Run the test at several replay speeds and record the summary each time:

| Replay speed | Packets/s captured | Flows scored | ms per flow | Memory | Alerts |
|---|---|---|---|---|---|
| 1x  | | | | | |
| 10x | | | | | |
| 50x | | | | | |
| 100x | | | | | |

Keep increasing the speed until the Pi starts **dropping packets** — the packets/s number
stops rising even though you asked for more. That point is the Pi's capacity limit, and
it is one of the most interesting numbers in the whole project.

Also run `htop` in a third window during a test and note the CPU percentage.

---

## Troubleshooting

**"Permission denied"** — the sensor needs `sudo` to capture packets.

**No alerts appear** — check the replay is actually running, and on Pi #2 run
`sudo tcpdump -i eth0 -c 20` to confirm packets are arriving. If tcpdump sees nothing,
the problem is the cable or the addresses, not the software.

**"REFUSING: eth0 has a default gateway"** — the cable is plugged into a real network.
Unplug it and connect the two Pis directly.

**The Pi is very slow** — use Raspberry Pi OS **Lite**. The desktop version wastes memory.

**Import errors for xgboost** — on a 32-bit OS, xgboost often fails. Re-flash with the
**64-bit** version.

---

## When you are stuck

Send Yaneth: the exact command you ran, the full error message, and the output of
`ip addr show eth0` on both Pis. Those three things solve almost every problem.
