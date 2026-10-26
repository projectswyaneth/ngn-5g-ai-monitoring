# Role D – AI assistant and dashboard

**Folders you own:** `assistant/`, `dashboard/`

## Your goal
An LLM assistant that explains alerts using RAG, a live dashboard, and a measured comparison (with vs without RAG).

## Week by week
- **Week 1:** install Ollama on the laptop; pull a model that fits the GPU memory (Task Manager → GPU → Dedicated memory: ~4 GB → 3B model, 6–8 GB → 7–8B quantized); pull `nomic-embed-text`. Collect documents into `assistant/docs/` (3GPP TS 23.501, 23.502, 33.501 PDFs from 3gpp.org, Open5GS and srsRAN docs, the dataset papers).
- **Week 2:** `assistant/build_index.py` (chunk + embed + store in Chroma); `assistant/ask.py` answering questions with sources. Write the team **runbook** (`assistant/docs/runbook.md`: "if X happens, check Y").
- **Week 3:** alert explanation (`assistant/explain_alert.py`) using example alerts from Role C.
- **Week 4:** `dashboard/app.py` (Streamlit); benchmark of 50 questions + 20 incidents; score correctness and hallucinations for LLM alone / LLM+RAG / LLM+RAG+alerts.
- **Week 5:** report chapter "AI assistant"; slides.

## Done means
- Assistant answers cite which document they used.
- Benchmark table with the three versions.
- Dashboard shows charts, alerts, explanations and a chat box.
- Clear statement: the assistant only suggests; humans decide.
