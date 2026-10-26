"""Shared settings and helpers for data collection on OUR OWN test network."""
import subprocess

UE_NS = "ue1"                 # network namespace of the software phone
UE_IF = "tun_srsue"           # phone's 5G interface (check: sudo ip netns exec ue1 ip a)
SERVER = "10.53.1.1"          # our own server (laptop side)
GATEWAY = "10.45.1.1"         # core gateway seen from the phone
WEB = f"http://{SERVER}:8080"
CORE_CONTAINER = "open5gs_5gc"  # check with: sudo docker ps


def in_ue(cmd, **kw):
    """Run a command inside the phone's network namespace."""
    return subprocess.run(["sudo", "ip", "netns", "exec", UE_NS] + cmd,
                          capture_output=True, text=True, **kw)


def sh(cmd, **kw):
    """Run a normal command on the laptop."""
    return subprocess.run(cmd, capture_output=True, text=True, **kw)
