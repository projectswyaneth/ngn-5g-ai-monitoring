# 5G Core Threat Monitor — live build

ChatGPT built the original cinematic replay dashboard. This copy adds a **live
mode** that reads real alerts off the Raspberry Pi edge sensor over MQTT.

## Run it

Open a terminal in this folder:

    py -m http.server 8000

Then open <http://localhost:8000>.

It must be served over `http://` (not opened as a file) because the page fetches
`data.json`, and it must be plain `http`, not `https`, so the browser will allow
the `ws://` connection to the broker.

## Two modes

**Replay** (default) — plays back `data.json`, the recorded offline evaluation
of the 5GC PFCP dataset. Use this when the Pis are not set up.

**Live** — click **Go live**. The page stops the replay and shows alerts
published by `pi2_sensor.py` running on `pi-sensor`, via the mosquitto broker on
`pi-traffic`. The address box next to the button is the broker's Wi-Fi IP.

While live:
- the header reads `LIVE · RASPBERRY PI EDGE SENSOR`
- the five tiles switch to live counts and the last detector scores
- the rogue-SMF path on the city map lights up while alerts are arriving
- each alert's briefing is tagged `Live · Raspberry Pi sensor`

Click **Stop live** to put the recording back.

## What live mode does NOT change

The packet-rate chart and the evaluation table still show the recorded capture.
Those are the offline results and they stay as they are — only the alert feed,
the tiles and the map are live.

## The chain

    pi-traffic  tcpreplay ──► Ethernet cable (N4) ──► pi-sensor  pi2_sensor.py
                                                             │
                                                   MQTT ngn/alerts
                                                             ▼
                                        mosquitto on pi-traffic (ws :9001)
                                                             │
                                                             ▼
                                              this page, in your browser

Start the sensor with MQTT on:

    sudo python3 -u pi2_sensor.py --iface eth0 --window 10 --mqtt 192.168.50.1

## Files

| File | What it is |
|---|---|
| `index.html` | the live build (same as `index_live.html`) |
| `index_replay_only.html` | ChatGPT's original, untouched |
| `data.json` | recorded offline evaluation |
| `city-intro-night.mp4`, `city-monitor-night.webp` | cinematic assets |
| `render_city_night.py` | regenerates the assets (optional) |
