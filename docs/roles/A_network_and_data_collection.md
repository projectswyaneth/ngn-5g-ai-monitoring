# Role A – Network and data collection lead

**Folders you own:** `network/`, `data_collection/`

## Your goal
A working software 5G network on the laptop and 15–20 labelled recording sessions in Google Drive.

## Week by week
- **Week 1:** check Virtualization is Enabled; install WSL2 Ubuntu 22.04; check SCTP (`checksctp`); install Docker; build srsRAN Project (with ZeroMQ) and srsRAN 4G (srsUE); start core → gNB → UE; ping. If SCTP is missing → Ubuntu virtual machine (Plan B). Follow `network/README.md` and Section 6 of the report.
- **Week 2:** start the server (`iperf3 -s`, `python3 -m http.server 8080`); test `data_collection/` scripts; record the first 3 sessions.
- **Week 3:** run 15–20 sessions with `session_runner.py` (can run overnight); upload to Drive `data/raw/Sxx/`.
- **Week 4:** help build the live pipeline for the demo.
- **Week 5:** write the report chapters "Testbed" and "Data collection"; demo rehearsal.

## Done means
- Screenshots of every terminal with the phone connected (IP shown).
- Each session folder has: `ue.pcap`, `core.pcap`, `core.log`, `gnb.log`, `ue.log`, `kpi.csv`, `diary.csv`.
- A table in `data/README` listing each session, date, duration and problems inside.

## Ask your AI assistant
"Here is CONTEXT.md and my role card. I am at step X and I see this error: …"
