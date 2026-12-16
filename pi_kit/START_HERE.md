# START HERE — Raspberry Pi task

**You do not need to wait for anyone.** Everything needed is in this folder,
including a sample capture file. No coding required.

**What we are building:** a real hardware intrusion detector for 5G core networks.
Pi #1 plays recorded 5G traffic onto an Ethernet cable. Pi #2 listens on that cable and
runs two machine-learning models **on its own processor** to spot the attack as it
happens. Our lecturer asked for a tangible product rather than a simulation — this is it.

```
  Pi #1  ───── Ethernet cable ─────  Pi #2
  TRAFFIC NODE   (these two only)    EDGE SENSOR
  192.168.50.1                       192.168.50.2
```

---

## Hard rules

1. That Ethernet cable connects **only the two Pis**. Never the university network, never
   a router. The replay script refuses to run if it detects a real network, but do not
   rely on it.
2. Use **Raspberry Pi OS Lite, 64-bit**. Not the desktop version, and not 32-bit —
   `xgboost` will not install on 32-bit and the whole thing stops there.

---

## Step 1 — Flash both SD cards (30 min)

1. On a laptop install **Raspberry Pi Imager**: https://www.raspberrypi.com/software/
2. Pick **Raspberry Pi OS Lite (64-bit)**.
3. Click the **gear icon** before writing and set:
   - hostname: `pi-sensor` for the first card, `pi-traffic` for the second
   - enable SSH, username `pi`, and a password you will remember
   - your Wi-Fi name and password, so you can log in without a monitor
4. Write card 1, then card 2.
5. Boot both Pis, wait two minutes, then from the laptop:
   ```
   ssh pi@pi-sensor.local
   ssh pi@pi-traffic.local
   ```
   If `.local` does not work, find the addresses in your router's device list.

**Done when:** you have a terminal open on both Pis.

---

## Step 2 — Link the two Pis (15 min) — THE IMPORTANT ONE

On **pi-traffic**:
```
sudo nmcli con add type ethernet ifname eth0 con-name link ip4 192.168.50.1/24
sudo nmcli con up link
```

On **pi-sensor**:
```
sudo nmcli con add type ethernet ifname eth0 con-name link ip4 192.168.50.2/24
sudo nmcli con up link
```

Plug the cable between the two Pis, then on **pi-traffic**:
```
ping -c 3 192.168.50.2
```

**Done when:** you get three replies. Message the group — this is the checkpoint that
proves the hardware demo is alive.

If you get nothing: push both cable ends until they click, check the link lights on the
sockets, and run `ip addr show eth0` on each Pi to confirm each has its address.

---

## Step 3 — Install the software (20 min, mostly waiting)

On **pi-traffic**:
```
sudo apt update && sudo apt install -y tcpreplay
```

On **pi-sensor**:
```
sudo apt update && sudo apt install -y python3-pip python3-numpy tcpdump
sudo pip3 install --break-system-packages scapy scikit-learn xgboost joblib paho-mqtt
```
That last command takes 10–20 minutes on a Pi. Let it finish.

**Done when** this prints `all good` on pi-sensor:
```
python3 -c "import scapy, sklearn, xgboost, joblib; print('all good')"
```

---

## Step 4 — Copy these files across (10 min)

From the laptop, in the folder where you unzipped this:

```
scp pi2_sensor.py edge_xgb.joblib edge_ae.joblib edge_scaler.joblib edge_meta.json pi@pi-sensor.local:~/
scp pi1_replay.sh sample_n4_30min.pcap pi@pi-traffic.local:~/
```

Then on **pi-traffic**:
```
chmod +x pi1_replay.sh
```

---

## Step 5 — The live test (10 min) — THE DEMO

Open two SSH windows.

**Window A — start the sensor on pi-sensor FIRST:**
```
sudo python3 pi2_sensor.py --iface eth0 --window 15
```
It prints the feature count and threshold, then waits.

**Window B — start the traffic on pi-traffic:**
```
./pi1_replay.sh sample_n4_30min.pcap 10
```

Within about 15 seconds, Window A starts printing:

```
  ALERT 14:32:11  supervised  PFCP DoS attack   10.10.0.5:8805 -> 10.10.0.9:8805  conf 0.97
[window] 23 flows scored in 41.2 ms (1.79 ms/flow) | packets 8422 | alerts 11
```

**That is the project working.** Record a video of the screen — we need it for the report
and the presentation.

Press **Ctrl+C** on the sensor. It prints a summary. **Copy that summary into
`RESULTS.md` — those are our hardware measurements.**

The sample capture is 30 minutes of real traffic, so at 10× it runs for about 3 minutes.
Use a higher number for a faster demo.

---

## Step 6 — Measurements (30 min, once step 5 works)

Run the test at several replay speeds and fill in `RESULTS.md` each time.

Keep increasing the speed until the packets-per-second figure **stops rising** even
though you asked for more. That is the Pi dropping packets, and that point is its
capacity limit — one of the most interesting numbers in the whole project.

Run `htop` in a third window during a test and note the CPU percentage.

---

## If something breaks

**"Permission denied"** — the sensor needs `sudo`.

**No alerts** — on pi-sensor run `sudo tcpdump -i eth0 -c 20` while the replay is running.
If tcpdump sees nothing, the problem is the cable or the addresses, not the software.

**"REFUSING: eth0 has a default gateway"** — the cable is plugged into a real network.

**`xgboost` will not install** — you are on 32-bit. Re-flash with the 64-bit image.

**The Pi is very slow** — you installed the desktop version. Use Lite.

**Only one Pi available?** Use it as **pi-sensor** and run the replay from a laptop
instead. The detection running on real hardware is what matters.

---

## When you are stuck

Send three things and almost any problem can be solved remotely:
1. the exact command you ran
2. the full error message
3. the output of `ip addr show eth0` on both Pis
