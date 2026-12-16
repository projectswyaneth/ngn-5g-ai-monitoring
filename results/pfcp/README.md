# First real results – 5GC PFCP Intrusion Detection Dataset

Dataset: 5GC PFCP Intrusion Detection Dataset (K3Y Ltd / SANCUS project, Zenodo record 7888347, CC BY 4.0).
Testbed in the dataset: Open5GS 5G core + UERANSIM. An attacker pretends to be an extra SMF and sends malicious
PFCP messages to the UPF on the N4 link. Four attacks, each recorded for about 4 hours:
Session **Establishment** DoS, Session **Deletion** DoS, Session **Modification** DoS (DROP flag) and (DUPL flag).

Script: `models/pfcp_experiments.py` (run: `python models/pfcp_experiments.py data/external/PFCP results/pfcp`).

## E1 – Classifying the attack type (5 classes, TCP/IP flow features, 120 s window)

Train/test split as provided by the dataset authors (balanced: ~110 test flows per class). IP addresses, ports,
flow IDs and timestamps removed.

| Model | Macro F1 (test) |
| --- | --- |
| Logistic Regression (baseline) | 0.535 |
| Random Forest | 0.842 |
| **XGBoost** | **0.867** |

Per class (XGBoost): Establishment DoS F1 0.96, Deletion DoS 0.91, Normal 0.90, Modification DROP 0.77, DUPL 0.80.
Most mistakes are between the two **Modification** attacks – they send the same message type and differ only in one
flag, which flow statistics cannot see. Most important features: backward packets/s, backward packet length (std,
mean), forward packet length mean.

Window size (15–240 s): XGBoost macro F1 0.79–0.87, best at 120 s (`window_vs_f1.png`).

## E2 – PFCP message-counter features instead of TCP/IP features

XGBoost macro F1 only 0.58–0.64. One feature (heartbeat request count) takes 93% of the importance, so these
counters alone do not separate the attacks well. Flow-level behaviour features work better.

## E3 – Why we remove IP addresses (data leakage)

| Window | XGBoost F1 **with** IPs/ports | XGBoost F1 **without** |
| --- | --- | --- |
| 15 s | 0.998 | 0.794 |
| 60 s | 0.996 | 0.834 |
| 120 s | 0.996 | 0.867 |

Keeping identifiers gives an almost perfect but **fake** score – the model memorises which addresses belong to the
attacker. Without them the model must learn behaviour. (No test row is an exact copy of a training row.)
Chart: `leakage_ids.png`.

## E4 – Detecting an attack type the model has never seen

Leave-one-attack-out: train on three attack recordings (all network functions, 120 s flows), test on the fourth.
Binary task: normal vs attack.

| Unseen attack | XGBoost recall | XGBoost false alarms | Autoencoder recall | Autoencoder false alarms |
| --- | --- | --- | --- | --- |
| Establishment DoS | 0.05 | 16% | **0.58** | **0.8%** |
| Deletion DoS | **0.55** | 12% | 0.00 | 26% |
| Modification (DROP) | **0.97** | 0.2% | 0.03 | 1.0% |
| Modification (DUPL) | **0.98** | 0.1% | 0.02 | 7.3% |

Findings:
- The supervised model only recognises a "new" attack if it resembles one it learned (the two Modification
  attacks are very similar, so each one is caught when the other is in training).
- The autoencoder (trained on normal traffic only) caught a large part of the Establishment flood that XGBoost
  missed completely, with very few false alarms – but it misses attacks that look like normal traffic.
- The two models are **complementary** → this supports combining them in our alert engine.
- False alarms rise on recordings from a different day, showing that "normal" changes between sessions (drift).

## Limitations (honest notes)

- The balanced split comes from the dataset authors; it is from the same recordings, so E1 scores are an upper bound.
  E4 is the harder, more realistic test.
- The autoencoder threshold (99th percentile of normal training error) was not tuned; tuning may change the balance.
- Only 120 s flows were used for E4.

## Files

`tcpip_120s_xgb_confusion.png`, `tcpip_120s_xgb_features.png`, `tcpip_120s_xgb_report.txt`, `window_vs_f1.png`,
`leakage_ids.png`, `unknown_attack_recall.png`, `pfcpapp_120s_*`, `pfcp_summary.json` (all numbers), `run_log.txt`.
