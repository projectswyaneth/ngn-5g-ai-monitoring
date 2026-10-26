# AI-Driven 5G Network Monitoring

**EE3363 Next Generation Networks – mini project, University of Sri Jayewardenepura**

We detect problems in a 5G network (faults, overloads and cyber-attacks) with machine learning, and an LLM assistant explains every alert in plain English.

![System](docs/fig_network.png)

## What is in this repository

| Folder | What it holds | Owner |
| --- | --- | --- |
| `docs/` | Project report (PDF), diagrams, data plan, Git guide, role cards | Everyone |
| `network/` | How to run the software 5G network (Open5GS + srsRAN + ZeroMQ) on a laptop | Role A |
| `data_collection/` | Scripts that record data from our own 5G network | Role A |
| `preprocessing/` | pcap → flows → labels → clean features | Role B |
| `models/` | XGBoost, autoencoder, LSTM training and evaluation | Role C |
| `assistant/` | LLM + RAG assistant (Ollama + Chroma) | Role D |
| `dashboard/` | Streamlit live dashboard | Role D |
| `edge_pi/` | Raspberry Pi edge detector (Flask API) | Role C |
| `data/` | **Empty in Git.** Real data lives in the shared Google Drive folder | – |
| `results/` | Final plots and tables for the report | Everyone |

## Our data plan (three layers)

1. **5G-CGAD** – public 5G core dataset from the University of Oulu (Open5GS + UERANSIM), raw PCAP + CSV, CC BY 4.0. **Guaranteed data.**
2. **5G-NIDD** – public dataset recorded on a real 5G test network (University of Oulu). Used to test our models on a different network.
3. **Our own data** – recorded from our laptop 5G network: normal traffic, faults and logs.

Details: [`docs/data_plan.md`](docs/data_plan.md).

## Quick start (for every team member)

```bash
git clone https://github.com/<owner>/ngn-5g-ai-monitoring.git
cd ngn-5g-ai-monitoring
python -m venv .venv
# Windows:  .venv\Scripts\activate      Linux/WSL:  source .venv/bin/activate
pip install -r requirements.txt
```

Repository owner: see [`docs/github_setup.md`](docs/github_setup.md) first.

Then read **your role card** in `docs/roles/` and the Git guide in [`docs/git_workflow.md`](docs/git_workflow.md).

## Working with Claude (or any AI assistant)

Start a new chat, upload [`CONTEXT.md`](CONTEXT.md) and your role card, then ask for help with your task. The assistant will then know the whole project.

## Team rules

- Never commit data files (pcap, CSV larger than a few MB) – put them in Google Drive.
- Work on your own branch, open a Pull Request, and ask one teammate to review.
- Everything runs on our **own isolated test network**. Never test on university, operator or internet networks.
- Cite every dataset and tool we use.

## Credits

Datasets: 5G-CGAD (University of Oulu, CC BY 4.0), 5G-NIDD (University of Oulu). Software: Open5GS, srsRAN, Argus, CICFlowMeter, scikit-learn, XGBoost, PyTorch, Ollama, Chroma, Streamlit.
