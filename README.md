# AI-Driven 5G Network Monitoring — N4 Sentinel

**Detecting control-plane (PFCP) attacks on the 5G core's N4 interface with machine learning — running live on two Raspberry Pis.**

> EE3363 Next Generation Networks — group mini project, University of Sri Jayewardenepura

![Hardware setup](docs/photos/hardware_setup.jpg)
*The N4 Sentinel appliance — two Raspberry Pis over a direct Ethernet (N4) link, an ESP32 status panel, and five labelled LED tubes representing the 5G links.*

![Live dashboard](docs/photos/dashboard_live.png)
*Live detection dashboard — PFCP attacks on the N4 interface, flagged in real time by XGBoost and the autoencoder.*

---

## Overview

The 5G core separates the **control plane (SMF)** from the **user plane (UPF)** — this is called **CUPS**. They talk over the **N4 interface** using the **PFCP** protocol (Packet Forwarding Control Protocol, UDP port 8805). PFCP messages **create, modify and delete** every subscriber session.

The problem: **PFCP has no per-message authentication** — 3GPP assumes N4 sits on a trusted network. Any host that can reach the UPF on port 8805 can send session commands. This project detects those attacks from **flow behaviour alone** (no IP addresses or ports), at the **edge**, on a Raspberry Pi beside the UPF (MEC), and streams the alerts **live** to a dashboard.

## The four attacks we detect

| Attack | PFCP message | Effect on users |
| --- | --- | --- |
| **Establishment flood** | Session Establishment (type 50) | UPF overloads; new users refused |
| **Deletion flood** | Session Deletion (type 54) | Real users suddenly lose internet |
| **Modification — DROP** | Session Modification (type 52, Apply-Action `0x01`) | User "connected" but nothing loads |
| **Modification — DUPL** | Session Modification (type 52, Apply-Action `0x12`) | Traffic duplicated / possibly copied |

## How it works

Two complementary models run on the sensor Pi:

- **XGBoost** (supervised) — recognises the attacks it was trained on.
- **Autoencoder** (anomaly detection) — learns what *normal* looks like, so it catches **unknown** attacks too.

A local **LLM + RAG assistant** (Ollama + Chroma) explains each alert in plain English.

```
PFCP packets  →  flow features  →  XGBoost + Autoencoder  →  alert  →  dashboard + LED tubes
```

## Results

| Model | Macro F1 |
| --- | --- |
| **XGBoost** | **0.867** |
| Random Forest | 0.834 |
| Logistic Regression | 0.535 |

Live on the Raspberry Pi:

- **1.46 ms** per flow, **0% packet loss** (50,000 / 50,000 packets)
- Models only **759 KB**, ~**168 MB** RAM
- A **brand-new, self-generated attack** (never seen in training) was caught by the autoencoder at **120× its anomaly threshold**

We also ran two honest **negative experiments** (an LSTM on packet rate, and an LSTM on flow sequences) — both lost to XGBoost, because these attacks are steady floods where sequence memory doesn't help.

## Live dashboard

![Dashboard intro](docs/photos/dashboard_intro.png)
*Cinematic intro screen (Open5GS incident reconstruction) shown before the live monitor opens.*

## Hardware

- **2 × Raspberry Pi 4** joined by a direct Ethernet cable — this cable *is* the N4 link (0% loss).
  - `pi-traffic` (192.168.50.1) — replays / generates PFCP traffic + runs the MQTT broker
  - `pi-sensor` (192.168.50.2) — runs the AI detector
- **ESP32 sentinel panel** — OLED status screen + INA219 power sensor + buzzer, driving **5 WS2812 LED tubes**. Each tube is a 5G link (Radio, N2, N4/PFCP, N3, N6); the N4 tube turns **red** on attack and the N6 tube (to the Internet) breaks up.

## Repository structure

| Folder | What it holds |
| --- | --- |
| `pi_kit/` | **Everything to run the live demo** — sensor, attack script, trained models, sample capture, setup guide |
| `dashboard_live/` | Real-time web dashboard (MQTT over WebSocket) |
| `esp32_sentinel/` | ESP32 firmware for the LED tubes, OLED and buzzer |
| `learn/` | Step-by-step model training and experiments (step1 … step15) |
| `models/` | Training scripts (XGBoost, autoencoder, LSTM) |
| `assistant/` | LLM + RAG alert explainer |
| `results/` | Evaluation plots, confusion matrices, reports |
| `docs/` | Report, diagrams, photos, data plan |
| `data/` | **Empty in Git** — the dataset lives on Google Drive (see `.gitignore`) |

## Quick start (live demo)

Everything for the demo is in [`pi_kit/`](pi_kit/) — see [`pi_kit/START_HERE.md`](pi_kit/START_HERE.md).

On the **sensor Pi**:

```bash
sudo python3 -u pi2_sensor.py --iface eth0 --window 10 --filter "udp port 8805" --mqtt pi-traffic.local
```

On the **traffic Pi** (run any attack):

```bash
# known-attack replay (XGBoost)
sudo tcpreplay -i eth0 --multiplier=20 --limit=50000 ~/sample_n4_30min.pcap

# live attack by type (autoencoder) — establishment / deletion / mod-drop / mod-dupl
sudo python3 pfcp_attack.py --attack establishment --target 192.168.50.2 --rate 400 --seconds 60
```

Then open the dashboard, enter `pi-traffic.local`, and press **Go live**.

## Dataset & research

Built on the **5G Core PFCP Intrusion Detection Dataset** (K3Y / SANCUS, CC BY 4.0) — [Zenodo 7888347](https://zenodo.org/records/7888347).

> G. Amponis, P. Radoglou-Grammatikis, et al., *"5G Core PFCP Intrusion Detection Dataset,"* IEEE MOCAST 2023.

This research documented the four PFCP attacks and released the dataset; our contribution is detecting them **live, on real edge hardware**, and measuring where deep learning helps and where it doesn't.

## Honest limitations

- Attacks are **replayed or generated** — the *detection* is genuinely live, but the traffic source is not an operator's production network.
- Only the **Establishment** attack was captured end-to-end on hardware; the rest use replay / live generation.
- One public dataset; a second PFCP dataset would strengthen the evaluation.

## Standards referenced

3GPP **TS 29.244** (PFCP), **TS 33.501** (5G security), **TS 23.501** (5G architecture).

## Team & Contributions

| Member | Index | Contribution |
| --- | --- | --- |
| **W.Y.H. De Alwis** (Yaneth) | 23/ENG/025 | ML models (XGBoost, autoencoder, LSTM), live edge sensor, dashboard, LLM/RAG assistant, system integration |
| **D.U.I. Samaranayaka** | — | Hardware implementation |
| **S.A.D.T. Nisal** | 23/ENG/088 | Hardware implementation |

---

*University of Sri Jayewardenepura · Department of Electrical and Electronic Engineering · EE3363 Next Generation Networks.*
