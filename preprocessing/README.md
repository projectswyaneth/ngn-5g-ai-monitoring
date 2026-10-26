# preprocessing/

| Script | Input → output |
| --- | --- |
| `pcap_to_flows.sh` | raw `.pcap` → flow CSV (Argus) |
| `label_flows.py` | our flow CSV + `diary.csv` → labelled flows |
| `clean_features.py` | any labelled flow CSV (ours, 5G-CGAD, 5G-NIDD) → clean Parquet ready for training |
| `make_timeseries.py` | one session folder → per-second table (KPIs + log counts + label) for the LSTM |

## First exercise with 5G-CGAD (Week 1–2)

```bash
# 1. raw packets -> flows (pick one PCAP from the dataset)
bash preprocessing/pcap_to_flows.sh data/external/5G-CGAD/<file>.pcap data/processed/cgad_sample_flows.csv
# 2. compare with the dataset's own CSV (number of flows, durations)
# 3. clean the provided CSV for training (check the real label column name first)
python preprocessing/clean_features.py data/external/5G-CGAD/<file>.csv data/processed/cgad_clean.parquet --label-col Label
```

Write every decision (and why) in `FEATURES.md` – it goes straight into the report.
