# models/

| Script | Model | Data |
| --- | --- | --- |
| `train_classifier.py` | Model 1: XGBoost (+ Random Forest, Logistic Regression baselines) | 5G-CGAD, 5G-NIDD, our flows |
| `train_autoencoder.py` | Model 2: autoencoder (+ Isolation Forest) – trained on normal only | same |
| `train_lstm.py` | Model 3: LSTM on 30-second KPI windows | our time series |
| `make_alerts.py` | Combines model outputs into alert JSON for the dashboard and LLM | – |

Quick test with a sample: `python models/train_classifier.py data/processed/cgad_clean.parquet --name cgad --max-rows 50000`

All plots, reports and summaries go to `results/`; trained models to `models/saved/` (not in Git).
