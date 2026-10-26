# Running the software 5G network

Full explanation: Section 6 of `docs/NGN_Project_Report_AI_5G_Network_Monitoring.pdf`.
Always cross-check with the official srsRAN tutorial "srsRAN gNB with srsUE":
https://docs.srsran.com/projects/project/en/latest/tutorials/source/srsUE/source/index.html

## Checklist

- [ ] Virtualization **Enabled** (Task Manager → Performance → CPU)
- [ ] WSL2 Ubuntu 22.04 installed (`wsl --install -d Ubuntu-22.04`), systemd on, `.wslconfig` memory set
- [ ] `checksctp` says SCTP is supported (otherwise use an Ubuntu VM – Plan B)
- [ ] Docker works (`sudo docker run hello-world`)
- [ ] srsRAN Project built with `-DENABLE_ZEROMQ=ON`
- [ ] srsRAN 4G (srsUE) built, cmake found ZeroMQ
- [ ] `gnb_zmq.yaml` and `ue_zmq.conf` downloaded from the tutorial into `network/configs/`
- [ ] Core → gNB → UE started; UE shows "PDU Session Establishment successful"
- [ ] Routes added, ping from `ue1` works
- [ ] Server running on 10.53.1.1 (`iperf3 -s`, `python3 -m http.server 8080`)

## Start / stop helper

`start_network.sh` prints the commands in the right order (run each in its own terminal).
Edit the paths at the top to match your machine.

## Notes for the team

Record here every problem you hit and how you fixed it – it becomes part of the report and the assistant's runbook.

| Date | Problem | Fix |
| --- | --- | --- |
| | | |
