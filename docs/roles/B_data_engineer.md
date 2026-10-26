# Role B – Data engineer (preprocessing)

**Folder you own:** `preprocessing/`

## Your goal
Clean, labelled, ready-to-train datasets in `data/processed/` – from 5G-CGAD, 5G-NIDD and our own sessions.

## Week by week
- **Week 1:** download 5G-CGAD (Layer 1) and try to get 5G-NIDD; open a PCAP in Wireshark; load the provided CSVs with pandas; count rows per label.
- **Week 2:** run `pcap_to_flows.sh` on one 5G-CGAD PCAP (raw → flows); compare with the dataset's own CSV. Write `clean_features.py` rules (missing values, infinities, drop IP/port columns, encode text columns).
- **Week 3:** process our own sessions: flows + `label_flows.py` with the diary; per-second time series with `make_timeseries.py`.
- **Week 4:** final datasets + statistics tables (rows per class before/after cleaning, feature list).
- **Week 5:** report chapter "Data preprocessing".

## Done means
- `data/processed/cgad_clean.parquet`, `nidd_clean.parquet` (if available), `own_flows_clean.parquet`, `own_timeseries.parquet`.
- A `preprocessing/FEATURES.md` with every feature and a one-line meaning.
- Splits by session/file (never random).
