# data_collection/

Scripts that record raw data from **our own** laptop 5G network (Layer 3 of the data plan).

| Script | What it does |
| --- | --- |
| `common.py` | Settings (namespace, interface, server IP, core container name) – **check these first** |
| `diary.py` | Writes `timestamp,event,label` rows (the labels) |
| `sampler.py` | Per-second KPIs: ping RTT, rx/tx bytes → `kpi.csv` |
| `traffic_gen.py` | Normal user traffic: browsing, downloads, video, speed tests, idle |
| `faults.py` | Problems we create on purpose: overload, high_delay, packet_loss, core_restart |
| `session_runner.py` | Runs a full automatic session: captures + traffic + faults + diary |

## Typical use

```bash
# network running (see network/README.md), server running on 10.53.1.1
ip a                                  # find the docker bridge that has 10.53.1.1 (br-xxxx)
sudo docker ps                        # check the core container name, update common.py
python3 data_collection/session_runner.py S01 --minutes 35 --bridge br-xxxx
```

Then copy `/tmp/gnb.log` and `/tmp/ue.log` (or the paths set in the configs) into `data/raw/S01/`, and upload the folder to Google Drive.
