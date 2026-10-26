# Data plan

Our project cannot fail because of data: Layer 1 already exists online.

| Layer | Dataset | Raw? | Use | If it fails |
| --- | --- | --- | --- | --- |
| 1 – Guaranteed | **5G-CGAD** (5G Core GTP-U Attack Dataset), University of Oulu, 2025 | PCAP + CSV | Main training data for attack classes; practise pcap → flows | Cannot fail – it is downloadable |
| 2 – Extra | **5G-NIDD**, University of Oulu, 2022 (real 5G test network) | pcapng + CSV | Test models on a different network; compare with paper | Skip it; Layer 1 is enough |
| 3 – Bonus | **Our own laptop 5G network** | pcap, logs, KPIs, diary | Normal traffic + fault classes; logs for the LLM | Project still finishes with Layers 1–2 |

## Downloads

- 5G-CGAD: https://etsin.fairdata.fi/dataset/5dad463d-0306-455f-b47a-bef771b819fc (DOI https://doi.org/10.23729/fd-b9459ea4-88a7-35c2-992e-f178a294c12d), license CC BY 4.0.
- 5G-NIDD: try Fairdata/Etsin first (DOI 10.23729/e80ac9df-d9fb-47e7-8d0d-01384a415361). IEEE DataPort (https://ieee-dataport.org/node/10203) shows a subscription requirement – ask the USJ library whether we have access. Paper: https://arxiv.org/abs/2212.01298

## Where data lives

Shared Google Drive folder `NGN-data/` with exactly this structure (same as the repo's `data/` folder, which stays empty in Git):

```
data/
  external/5G-CGAD/      downloaded files, unchanged
  external/5G-NIDD/      downloaded files, unchanged
  raw/S01/ ...           our own recording sessions
  processed/             outputs of preprocessing (CSV/Parquet)
```

Never edit files inside `external/` or `raw/`. Always write new files to `processed/`.

## Our own classes

normal, overload, high_delay, packet_loss, core_restart, gnb_restart, reg_failure

## How to cite

- 5G-CGAD: S. P. Wengappuli Arachchige et al., "5G Core GTP-U Attack Dataset", University of Oulu, 2025, CC BY 4.0, DOI 10.23729/fd-b9459ea4-88a7-35c2-992e-f178a294c12d.
- 5G-NIDD: S. Samarakoon et al., "5G-NIDD: A Comprehensive Network Intrusion Detection Dataset Generated over 5G Wireless Network", arXiv:2212.01298, 2022.
