"""Turns model outputs into alert records (JSON) that the dashboard and LLM assistant read.

Example:
    from models.make_alerts import make_alert
    alert = make_alert("overload", 0.93, source="xgboost",
                       top_features={"rx_bps": 9.1e7, "rtt_mean5": 48.0})
"""
import json
import time
import uuid

SEVERITY = {"normal": "info", "high_delay": "warning", "packet_loss": "warning",
            "overload": "warning", "core_restart": "critical", "gnb_restart": "critical",
            "reg_failure": "critical", "unknown_anomaly": "warning"}


def make_alert(kind, confidence, source, top_features=None, log_lines=None, ts=None):
    return {
        "id": uuid.uuid4().hex[:8],
        "time": ts or time.time(),
        "type": kind,
        "severity": SEVERITY.get(kind, "critical"),     # attack classes default to critical
        "confidence": round(float(confidence), 3),
        "source_model": source,
        "top_features": top_features or {},
        "log_lines": (log_lines or [])[-50:],
    }


def combine(xgb_label, xgb_conf, ae_anomaly, lstm_label=None):
    """Simple rule engine joining the three models."""
    if xgb_label != "normal" and xgb_conf >= 0.7:
        return xgb_label, xgb_conf, "xgboost"
    if lstm_label and lstm_label != "normal":
        return lstm_label, 0.7, "lstm"
    if ae_anomaly:
        return "unknown_anomaly", 0.6, "autoencoder"
    return "normal", xgb_conf, "xgboost"


if __name__ == "__main__":
    print(json.dumps(make_alert(*combine("overload", 0.93, False), top_features={"rx_bps": 9.1e7}), indent=2))
