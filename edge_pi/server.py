"""Raspberry Pi edge detector: serves Model 1 over a small web API.

On the Pi:
    pip install flask xgboost scikit-learn joblib pandas
    python server.py models/cgad_xgboost.joblib        # copy the .joblib from the laptop first

From the laptop:
    python edge_pi/client.py http://<pi-ip>:5000 data/processed/cgad_clean.parquet
"""
import sys
import time

import joblib
import pandas as pd
from flask import Flask, jsonify, request

bundle = joblib.load(sys.argv[1] if len(sys.argv) > 1 else "model.joblib")
model, feats, classes = bundle["model"], bundle["features"], bundle["classes"]
app = Flask(__name__)


@app.post("/predict")
def predict():
    rows = request.get_json()["rows"]
    X = pd.DataFrame(rows).reindex(columns=feats, fill_value=0).values
    t0 = time.perf_counter()
    proba = model.predict_proba(X)
    ms = 1000 * (time.perf_counter() - t0)
    out = [{"label": classes[p.argmax()], "confidence": float(p.max())} for p in proba]
    return jsonify({"predictions": out, "inference_ms": ms, "rows": len(rows)})


@app.get("/health")
def health():
    return {"ok": True, "classes": classes}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
