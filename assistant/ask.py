"""Ask the assistant a question from the command line.

Usage:
    python assistant/ask.py "What does the AMF do during registration?"
    python assistant/ask.py --no-rag "What does the AMF do?"     # for the with/without RAG comparison
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rag  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("question"); ap.add_argument("--no-rag", action="store_true")
a = ap.parse_args()
text, sources = rag.answer(a.question, use_rag=not a.no_rag)
print(text)
if sources:
    print("\nRetrieved from:", ", ".join(dict.fromkeys(sources)))
