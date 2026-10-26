"""Explains one alert (JSON from models/make_alerts.py) in plain English.

Usage: python assistant/explain_alert.py results/example_alert.json
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rag  # noqa: E402

TEMPLATE = (
    "Explain this network alert for an engineer. Use these headings: "
    "What happened, Evidence, Likely cause, Suggested action (for a human to approve), Confidence."
)


def explain(alert):
    data = json.dumps({k: v for k, v in alert.items() if k != "log_lines"}, indent=2)
    logs = "\n".join(alert.get("log_lines", [])[-30:])
    question = f"{TEMPLATE}\nAlert type: {alert.get('type')}"
    return rag.answer(question, extra_context=f"{data}\n\nRecent log lines:\n{logs}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    text, sources = explain(json.load(open(sys.argv[1])))
    print(text)
    print("\nRetrieved from:", ", ".join(dict.fromkeys(sources)))
