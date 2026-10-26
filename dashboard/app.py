"""Streamlit dashboard: KPI charts, alerts and the AI assistant.

Run: streamlit run dashboard/app.py
Reads: a time-series CSV (from preprocessing/make_timeseries.py) and alerts in results/alerts/*.json
"""
import glob
import json
import os
import sys

import pandas as pd
import streamlit as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "assistant"))

st.set_page_config(page_title="5G AI Monitor", layout="wide")
st.title("AI-Driven 5G Network Monitoring")

ts_files = sorted(glob.glob(os.path.join(ROOT, "data", "processed", "*timeseries*.csv")))
col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("Network health")
    if ts_files:
        f = st.selectbox("Session", ts_files, format_func=os.path.basename)
        ts = pd.read_csv(f)
        ts["time"] = pd.to_datetime(ts["sec"], unit="s")
        st.line_chart(ts.set_index("time")[["rx_bps", "tx_bps"]], height=220)
        st.line_chart(ts.set_index("time")[["rtt_ms"]], height=180)
        if "label" in ts:
            probs = sorted(set(ts.label) - {"normal"})
            st.caption("Problem periods in this session: " + (", ".join(probs) or "none"))
    else:
        st.info("No time-series files yet in data/processed/.")

with col2:
    st.subheader("Alerts")
    alerts = [json.load(open(p)) for p in sorted(glob.glob(os.path.join(ROOT, "results", "alerts", "*.json")))]
    icon = {"critical": "🔴", "warning": "🟠", "info": "🔵"}
    chosen = None
    for al in reversed(alerts[-20:]):
        label = f"{icon.get(al['severity'], '⚪')} {al['type']} ({al['confidence']:.2f})"
        if st.button(label, key=al["id"]):
            chosen = al
    if not alerts:
        st.write("No alerts.")
    if chosen:
        st.json({k: v for k, v in chosen.items() if k != "log_lines"})
        if st.button("Explain with AI assistant"):
            from explain_alert import explain
            with st.spinner("Thinking..."):
                text, src = explain(chosen)
            st.markdown(text)

st.subheader("Ask the assistant")
q = st.text_input("Question about the network or 5G")
if q:
    import rag
    with st.spinner("Thinking..."):
        text, src = rag.answer(q)
    st.markdown(text)
    if src:
        st.caption("Sources: " + ", ".join(dict.fromkeys(src)))
