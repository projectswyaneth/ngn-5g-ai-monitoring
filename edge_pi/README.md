# edge_pi/ – Raspberry Pi edge detector

1. Install Raspberry Pi OS (64-bit) with Raspberry Pi Imager; connect the Pi to the same network as the laptop.
2. On the Pi: `pip install flask xgboost scikit-learn joblib pandas` (use a virtual environment).
3. Copy `models/saved/<name>_xgboost.joblib` and `server.py` to the Pi; run `python server.py <name>_xgboost.joblib`.
4. On the laptop: `python edge_pi/client.py http://<pi-ip>:5000 data/processed/<file>.parquet`
5. Record inference time on the Pi vs the laptop for the report.

Tip: install the same xgboost and scikit-learn versions on the laptop and the Pi, otherwise loading the model can fail.
