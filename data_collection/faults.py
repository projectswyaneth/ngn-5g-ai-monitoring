"""Network problems we create on purpose on OUR OWN laptop network (labelled fault data).

Each fault has start() and stop(). Used by session_runner.py.
Labels: overload, high_delay, packet_loss, core_restart
(gnb_restart and reg_failure are done by hand – see the report, Section 7.4.)
"""
import subprocess
import time

from common import CORE_CONTAINER, SERVER, UE_IF, UE_NS, in_ue, sh

_procs = {}


def overload_start():
    # several heavy speed tests at once to our own server
    _procs["overload"] = subprocess.Popen(
        ["sudo", "ip", "netns", "exec", UE_NS, "iperf3", "-c", SERVER,
         "-u", "-b", "100M", "-P", "4", "-t", "600"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def overload_stop():
    p = _procs.pop("overload", None)
    if p:
        p.terminate()
    sh(["sudo", "pkill", "-f", f"iperf3 -c {SERVER} -u"])


def _netem(args):
    in_ue(["tc", "qdisc", "replace", "dev", UE_IF, "root", "netem"] + args)


def netem_stop():
    in_ue(["tc", "qdisc", "del", "dev", UE_IF, "root"])


def core_restart_start():
    sh(["sudo", "docker", "restart", CORE_CONTAINER])


FAULTS = {
    "overload":     (overload_start, overload_stop),
    "high_delay":   (lambda: _netem(["delay", "150ms", "30ms"]), netem_stop),
    "packet_loss":  (lambda: _netem(["loss", "5%"]), netem_stop),
    "core_restart": (core_restart_start, lambda: time.sleep(1)),
}
