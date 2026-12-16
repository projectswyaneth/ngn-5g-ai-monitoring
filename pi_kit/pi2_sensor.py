#!/usr/bin/env python3
"""
5G Edge Threat Sensor  --  runs on Raspberry Pi #2.

Sniffs packets off the wire, assembles them into flows over a sliding window,
computes the 18 features the edge models were trained on, and runs BOTH
detectors on-device. Alerts are printed and optionally published over MQTT.

Usage:
    sudo python3 pi2_sensor.py --iface eth0
    sudo python3 pi2_sensor.py --iface eth0 --window 10 --mqtt 192.168.50.1

Press Ctrl+C to stop; a summary of throughput and latency is printed on exit.
"""
import argparse, json, os, statistics, sys, time
from collections import defaultdict

import joblib
import numpy as np

try:
    from scapy.all import sniff, IP, TCP, UDP
except ImportError:
    sys.exit("scapy is missing. Install it with:  sudo pip3 install scapy")

HERE = os.path.dirname(os.path.abspath(__file__))


# ----------------------------------------------------------------- flow state
class Flow:
    """One conversation between two endpoints, in one direction pair."""

    def __init__(self, key, now):
        self.key = key
        self.start = now
        self.last = now
        self.times = []          # arrival times, for inter-arrival statistics
        self.fwd_len = []        # payload sizes, forward direction
        self.bwd_len = []        # payload sizes, backward direction

    def add(self, now, payload_len, forward):
        self.last = now
        self.times.append(now)
        (self.fwd_len if forward else self.bwd_len).append(payload_len)

    def features(self):
        """Return the 18 features, in the exact order the models expect.

        Units match CICFlowMeter, which is what the models were trained on:
        durations and inter-arrival times are in MICROSECONDS.
        """
        dur_s = max(self.last - self.start, 1e-6)
        dur_us = dur_s * 1e6

        f, b = self.fwd_len, self.bwd_len
        allp = f + b
        n_f, n_b = len(f), len(b)

        iats = [(self.times[i] - self.times[i - 1]) * 1e6
                for i in range(1, len(self.times))]

        def mean(v):
            return float(np.mean(v)) if v else 0.0

        def std(v):
            return float(np.std(v)) if len(v) > 1 else 0.0

        return [
            dur_us,                                  # Flow Duration
            n_f,                                     # Tot Fwd Pkts
            n_b,                                     # Tot Bwd Pkts
            float(sum(f)),                           # TotLen Fwd Pkts
            float(sum(b)),                           # TotLen Bwd Pkts
            n_f / dur_s,                             # Fwd Pkts/s
            n_b / dur_s,                             # Bwd Pkts/s
            (n_f + n_b) / dur_s,                     # Flow Pkts/s
            (sum(f) + sum(b)) / dur_s,               # Flow Byts/s
            mean(f), std(f),                         # Fwd Pkt Len Mean / Std
            mean(b), std(b),                         # Bwd Pkt Len Mean / Std
            mean(allp), std(allp),                   # Pkt Len Mean / Std
            mean(iats), std(iats),                   # Flow IAT Mean / Std
            float(int(n_b / n_f)) if n_f else 0.0,   # Down/Up Ratio
        ]


# ----------------------------------------------------------------- the sensor
class Sensor:
    def __init__(self, window, mqtt_host, topic, quiet):
        self.window = window
        self.quiet = quiet
        self.flows = {}
        self.next_flush = time.time() + window

        self.xgb = joblib.load(os.path.join(HERE, "edge_xgb.joblib"))
        self.ae = joblib.load(os.path.join(HERE, "edge_ae.joblib"))
        self.scaler = joblib.load(os.path.join(HERE, "edge_scaler.joblib"))
        meta = json.load(open(os.path.join(HERE, "edge_meta.json")))
        self.names = meta["features"]
        self.threshold = meta["ae_threshold"]

        self.packets = 0
        self.scored = 0
        self.alerts = 0
        self.latencies = []
        self.t0 = time.time()

        self.mqtt = None
        if mqtt_host:
            try:
                import paho.mqtt.client as m
                # paho 2.x requires a callback API version; paho 1.x does not.
                try:
                    self.mqtt = m.Client(m.CallbackAPIVersion.VERSION2)
                except AttributeError:
                    self.mqtt = m.Client()
                self.mqtt.connect(mqtt_host, 1883, 60)
                self.mqtt.loop_start()
                self.topic = topic
                print(f"[mqtt] publishing to {mqtt_host} on topic '{topic}'")
            except Exception as e:                       # keep sensing regardless
                print(f"[mqtt] disabled ({e})")
                self.mqtt = None

        print(f"[sensor] {len(self.names)} features, "
              f"anomaly threshold {self.threshold:.5f}, window {window}s")

    # ---- packet callback
    def on_packet(self, pkt):
        if IP not in pkt:
            return
        ip = pkt[IP]
        if UDP in pkt:
            l4, proto = pkt[UDP], 17
        elif TCP in pkt:
            l4, proto = pkt[TCP], 6
        else:
            return

        payload = len(l4.payload)
        now = float(pkt.time)
        self.packets += 1

        a = (ip.src, l4.sport)
        b = (ip.dst, l4.dport)
        forward = a <= b                       # canonical direction, stable per flow
        key = (a, b, proto) if forward else (b, a, proto)

        flow = self.flows.get(key)
        if flow is None:
            flow = self.flows[key] = Flow(key, now)
        flow.add(now, payload, forward)

        if time.time() >= self.next_flush:
            self.flush()

    # ---- score everything collected in this window
    def flush(self):
        self.next_flush = time.time() + self.window
        if not self.flows:
            return

        keys = list(self.flows)
        X = np.array([self.flows[k].features() for k in keys], dtype=float)
        X[~np.isfinite(X)] = 0.0

        t_start = time.perf_counter()
        prob = self.xgb.predict_proba(X)[:, 1]
        Z = np.clip(self.scaler.transform(np.log1p(np.abs(X))), -8, 8)
        err = ((self.ae.predict(Z) - Z) ** 2).mean(1)
        elapsed_ms = (time.perf_counter() - t_start) * 1000

        self.scored += len(keys)
        self.latencies.append(elapsed_ms / len(keys))

        for i, k in enumerate(keys):
            (src, sp), (dst, dp), proto = k
            if prob[i] > 0.5:
                kind, det, conf = "PFCP DoS attack", "supervised", float(prob[i])
            elif err[i] > self.threshold:
                kind, det, conf = "Unknown anomaly", "anomaly", float(err[i] / self.threshold)
            else:
                continue

            self.alerts += 1
            alert = {
                "time": time.strftime("%H:%M:%S"),
                "src": f"{src}:{sp}", "dst": f"{dst}:{dp}",
                "proto": "UDP" if proto == 17 else "TCP",
                "detector": det, "type": kind, "confidence": round(conf, 3),
                "pkts": len(self.flows[k].times),
            }
            if not self.quiet:
                print(f"  ALERT {alert['time']}  {det:<10} {kind:<20} "
                      f"{alert['src']} -> {alert['dst']}  conf {conf:.2f}")
            if self.mqtt:
                self.mqtt.publish(self.topic, json.dumps(alert))

        print(f"[window] {len(keys)} flows scored in {elapsed_ms:.1f} ms "
              f"({elapsed_ms/len(keys):.2f} ms/flow) | packets {self.packets} "
              f"| alerts {self.alerts}")
        self.flows.clear()

    # ---- closing report (these are your measurement results)
    def report(self):
        secs = time.time() - self.t0
        print("\n================ edge sensor summary ================")
        print(f"  run time            : {secs:.1f} s")
        print(f"  packets captured    : {self.packets}  ({self.packets/secs:.0f} pkt/s)")
        print(f"  flows scored        : {self.scored}")
        print(f"  alerts raised       : {self.alerts}")
        if self.latencies:
            print(f"  inference per flow  : mean {statistics.mean(self.latencies):.2f} ms, "
                  f"max {max(self.latencies):.2f} ms")
        try:
            rss = int(open(f"/proc/{os.getpid()}/status").read()
                      .split("VmRSS:")[1].split()[0]) / 1024
            print(f"  memory used         : {rss:.0f} MB")
        except Exception:
            pass
        print("=====================================================")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--iface", default="eth0", help="interface to sniff")
    ap.add_argument("--window", type=float, default=10.0, help="seconds per scoring window")
    ap.add_argument("--mqtt", default=None, help="MQTT broker IP (optional)")
    ap.add_argument("--topic", default="ngn/alerts")
    ap.add_argument("--filter", default="ip", help="BPF capture filter")
    ap.add_argument("--quiet", action="store_true", help="only print window summaries")
    a = ap.parse_args()

    s = Sensor(a.window, a.mqtt, a.topic, a.quiet)
    print(f"[sensor] listening on {a.iface} (filter: {a.filter}) -- Ctrl+C to stop\n")
    try:
        sniff(iface=a.iface, filter=a.filter, prn=s.on_packet, store=False)
    except KeyboardInterrupt:
        pass
    except PermissionError:
        sys.exit("Permission denied: run with sudo.")
    finally:
        s.flush()
        s.report()


if __name__ == "__main__":
    main()
