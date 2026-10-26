# Role C – ML engineer

**Folders you own:** `models/`, `edge_pi/`

## Your goal
Three trained, fairly evaluated models plus a model running live on the Raspberry Pi.

## Week by week
- **Week 1:** with the 5G-CGAD CSV, run `models/train_classifier.py` (XGBoost + Random Forest + Logistic Regression baselines). Look at the confusion matrix and feature importance.
- **Week 2:** proper splits (by file/session), class weights, tuning; write results into `results/`.
- **Week 3:** `models/train_autoencoder.py` (trained on normal only) + Isolation Forest; "hidden class" test (leave one attack/fault type out of training).
- **Week 4:** `models/train_lstm.py` on per-second windows; combine into alerts (`models/make_alerts.py`); copy Model 1 to the Pi (`edge_pi/`) and measure inference time.
- **Week 5:** report chapter "Models and results".

## Done means
- Per-class precision/recall/F1 tables and confusion matrix images in `results/`.
- Detection delay and false alarms per hour on our own sessions.
- Inference time: laptop vs Raspberry Pi.
- Comparison with the 5G-CGAD / 5G-NIDD papers.
