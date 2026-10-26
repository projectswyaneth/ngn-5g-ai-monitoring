# Project context (give this file to your AI assistant at the start of a chat)

## Who we are
A group of 3rd-year Electronics & Communication Engineering students at the University of Sri Jayewardenepura, Sri Lanka. Module: **EE3363 Next Generation Networks**, Assignment 1 (group mini project). We are curious beginners in AI/ML, learning by building. Please explain things in **simple English** and step by step.

## The project in one sentence
We run (or use data from) a 5G network, collect raw data, train ML models that detect problems (faults, overloads, cyber-attacks), and add an LLM assistant that explains each alert in plain English and suggests a fix.

## System design
1. **5G network (software):** Open5GS 5G core (Docker) + srsRAN gNB + srsUE, linked by a ZeroMQ virtual radio, on one laptop (Windows 11 + WSL2 Ubuntu 22.04, 16 GB RAM, NVIDIA RTX GPU). Phone IPs 10.45.x.x, core 10.53.1.2, gNB/host 10.53.1.1.
2. **Raw data:**
   - Public **5G-CGAD** (University of Oulu, 2025): Open5GS + UERANSIM, 30 UEs, 3 gNBs; PCAP + CICFlowMeter CSV (84 features); labels BENIGN, GTP-ENCAPSULATION, GTP-MALFORMED, DDOS, INTRA-UPF-DOS, GTP-BRUTEFORCE; CC BY 4.0.
   - Public **5G-NIDD** (University of Oulu, 2022): real 5G test network; pcapng + Argus flow CSV (112 features); benign + 9 attack classes.
   - **Our own recordings:** phone-side and core-side pcap, gNB/UE/core logs, per-second KPIs (ping RTT, rx/tx bytes), and an event diary CSV (`timestamp,event,label`, event = start/end) used for labelling. Our own classes: normal, overload, high_delay, packet_loss, core_restart, gnb_restart, reg_failure.
3. **Preprocessing:** pcap → flows (Argus or CICFlowMeter) → labels from diary → cleaning (no IPs/ports as features) → feature engineering → per-second time series windows (30 s, step 5 s) → split **by session/file, never randomly**.
4. **Models:**
   - Model 1: XGBoost classifier (attack/fault type), baselines Random Forest and Logistic Regression.
   - Model 2: Autoencoder (trained on normal only) + Isolation Forest baseline, for unknown anomalies.
   - Model 3: LSTM on per-second KPI windows.
   - Alerts = JSON records combining the three.
5. **AI assistant (Model 4):** RAG with Ollama (local LLM on the RTX GPU) + Chroma vector DB over 3GPP specs (TS 23.501, 23.502, 33.501), Open5GS/srsRAN docs, dataset papers and our own runbook. Input: alert JSON + related logs + KPI summary. Output: what happened, evidence, likely cause, suggested action. It only suggests – a human approves actions.
6. **Dashboard:** Streamlit (live charts, alerts, LLM explanation, chat).
7. **Edge AI:** Raspberry Pi runs Model 1 behind a Flask API; we measure inference time.

## Evaluation
Per-class precision/recall/F1, confusion matrices, detection delay, false alarms per hour, inference time (laptop vs Pi), comparison with published dataset papers, and for the LLM: accuracy and hallucination rate with vs without RAG on a 50-question benchmark.

## Repository layout
`network/`, `data_collection/`, `preprocessing/`, `models/`, `assistant/`, `dashboard/`, `edge_pi/`, `docs/`, `results/`. Data is NOT in Git – it lives in a shared Google Drive folder with the same `data/raw`, `data/processed`, `data/external` structure.

## Timeline
5 weeks. Week 1 network + datasets downloaded; Week 2 collection + preprocessing; Week 3 models; Week 4 LSTM, assistant, dashboard, Pi; Week 5 report + demo.

## Rules
Only our own isolated test network; never test on real networks. Cite all datasets and tools.
