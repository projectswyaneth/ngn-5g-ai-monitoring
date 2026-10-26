# Team runbook (the assistant reads this)

Write what an engineer should check for each problem. Keep adding real fixes from our testbed.

## overload
- Signs: throughput near the link maximum, rising ping delay, many simultaneous large flows.
- Check: which phone/flow uses most traffic (dashboard top flows).
- Action (human approves): rate-limit the heavy flow, or move traffic to another cell/slice.

## high_delay
- Signs: ping RTT much higher than normal, throughput may stay normal.
- Check: queueing/congestion, radio conditions, extra processing delay.
- Action: find the congested link; check for traffic shaping rules left active.

## packet_loss
- Signs: missing ping replies, TCP retransmissions, lower throughput.
- Check: radio link quality, interface errors, overloaded queues.

## core_restart
- Signs: all sessions released at once, ping lost for many seconds, core log shows startup messages, gNB loses its NG connection.
- Check: core container status (`docker ps`), core logs for the reason.
- Action: confirm the core is back, then confirm phones re-registered.

## gnb_restart
- Signs: radio link lost for all phones, gNB log shows startup.
- Action: confirm gNB reconnected to the AMF and phones re-attached.

## reg_failure
- Signs: core log shows registration/authentication reject for a phone.
- Check: SIM credentials (IMSI, key, OPc) in the subscriber database vs the phone configuration.

## unknown_anomaly
- Signs: autoencoder flagged unusual traffic that the classifier calls normal.
- Action: look at the top features and log lines; label it if it repeats.
