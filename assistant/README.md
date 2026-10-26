# assistant/ – LLM + RAG

1. Install Ollama (https://ollama.com), then `ollama pull nomic-embed-text` and a chat model that fits your GPU (default `llama3.2:3b`; set `NGN_CHAT_MODEL` to change).
2. Put documents in `assistant/docs/`: 3GPP TS 23.501, 23.502, 33.501 (free PDFs from 3gpp.org), Open5GS and srsRAN docs, the 5G-CGAD/5G-NIDD papers, and our `runbook.md`.
3. `python assistant/build_index.py`
4. `python assistant/ask.py "What is the role of the UPF?"`
5. `python assistant/explain_alert.py <alert.json>`

**Evaluation:** write `benchmark.csv` (question, correct_answer) with 50 rows; run each question with `--no-rag` and with RAG; mark correct / wrong / hallucinated.
