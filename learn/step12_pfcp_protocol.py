import collections, glob, json
import dpkt

ROOT = r"C:\Users\User\Documents\GitHub\ngn-5g-ai-monitoring\data\external\PFCP"
PFCP_PORT = 8805

TYPES = {1:"Heartbeat Request", 2:"Heartbeat Response",
         5:"Association Setup Request", 6:"Association Setup Response",
         50:"Session Establishment Request", 51:"Session Establishment Response",
         52:"Session Modification Request", 53:"Session Modification Response",
         54:"Session Deletion Request", 55:"Session Deletion Response",
         56:"Session Report Request", 57:"Session Report Response"}

# Apply Action flags, 3GPP TS 29.244 section 8.2.26
FLAGS = {1:"DROP", 2:"FORW", 4:"BUFF", 8:"NOCP", 16:"DUPL"}

CAPS = [("Establishment", "PFCP Session Establishment DoS Attack", None),
        ("Deletion",      "PFCP Session Deletion DoS Attack",      None),
        ("Mod DROP",      "PFCP Session Modification DoS Attack",  "DROP"),
        ("Mod DUPL",      "PFCP Session Modification DoS Attack",  "DUPL")]

def pfcp_packets(path, limit=None):
    """Yield the PFCP payload of every packet on port 8805."""
    with open(path, "rb") as f:
        try:
            reader = dpkt.pcapng.Reader(f)
        except Exception:
            f.seek(0); reader = dpkt.pcap.Reader(f)
        n = 0
        for ts, buf in reader:
            try:
                udp = dpkt.ethernet.Ethernet(buf).data.data
                if udp.sport != PFCP_PORT and udp.dport != PFCP_PORT:
                    continue
                p = bytes(udp.data)
                if len(p) < 2:
                    continue
                yield p
                n += 1
                if limit and n >= limit:
                    return
            except Exception:
                pass

def message_mix(path):
    c = collections.Counter()
    for p in pfcp_packets(path):
        c[p[1]] += 1
    return c

def walk_ies(body, out, depth=0):
    """Walk PFCP Information Elements, recursing into grouped ones."""
    i = 0
    while i + 4 <= len(body):
        t = int.from_bytes(body[i:i+2], "big")
        l = int.from_bytes(body[i+2:i+4], "big")
        if l == 0 or i + 4 + l > len(body):
            break
        v = body[i+4:i+4+l]
        if t == 44 and v:                 # 44 = Apply Action
            out[v[0]] += 1
        elif t in (1, 3, 5, 9, 10, 11) and depth < 3:   # grouped IEs
            walk_ies(v, out, depth + 1)
        i += 4 + l
    return out

def apply_actions(path, msg_type=52, limit=3000):
    c = collections.Counter(); n = 0
    for p in pfcp_packets(path):
        if len(p) < 16 or p[1] != msg_type:
            continue
        offset = 16 if (p[0] & 1) else 8   # SEID present?
        walk_ies(p[offset:], c)
        n += 1
        if n >= limit:
            break
    return c, n

results = {}

# ---- A. legitimate SMF vs the rogue SMF ------------------------------------
print("A. Who sends what on N4  (Establishment capture)")
base = f"{ROOT}\\PFCP Session Establishment DoS Attack"
for nf in ["SMF", "MSMF"]:
    g = glob.glob(f"{base}\\*\\*\\PCAP Files\\{nf}.pcap")
    if not g: continue
    c = message_mix(g[0]); total = sum(c.values())
    label = "legitimate SMF" if nf == "SMF" else "rogue SMF (attacker)"
    print(f"\n  {nf}.pcap -- {label}: {total} PFCP messages in ~4 h")
    for t, k in c.most_common(5):
        print(f"     {TYPES.get(t, t):<34}{k:>8}  {100*k/total:5.1f}%")
    results[f"who_{nf}"] = {TYPES.get(t, str(t)): k for t, k in c.items()}

# ---- B. message mix per attack ---------------------------------------------
print("\n\nB. PFCP message mix at the UPF, per attack")
for name, folder, marker in CAPS:
    g = glob.glob(f"{ROOT}\\{folder}\\*\\*\\PCAP Files\\UPF.pcap")
    if marker: g = [x for x in g if marker in x]
    if not g: continue
    c = message_mix(g[0]); total = sum(c.values())
    print(f"\n  {name}: {total} messages = {total/14400:.1f} msg/s")
    for t, k in c.most_common(4):
        print(f"     {TYPES.get(t, t):<34}{k:>8}  {100*k/total:5.1f}%")
    results[name] = {"total": total, "rate_per_s": round(total/14400, 2),
                     "mix": {TYPES.get(t, str(t)): k for t, k in c.most_common(6)}}

# ---- C. the one byte that separates the Modification attacks ---------------
print("\n\nC. Apply Action flag inside Session Modification Requests")
for name, marker in [("Mod DROP", "DROP"), ("Mod DUPL", "DUPL")]:
    g = [x for x in glob.glob(
         f"{ROOT}\\PFCP Session Modification DoS Attack\\*\\*\\PCAP Files\\UPF.pcap")
         if marker in x]
    if not g: continue
    c, n = apply_actions(g[0])
    print(f"\n  {name}: {n} Session Modification Requests parsed")
    for val, k in c.most_common(3):
        bits = "+".join(FLAGS[b] for b in sorted(FLAGS) if val & b) or "none"
        print(f"     Apply Action = 0x{val:02x}  {bits:<14}{k:>7}")
    results[f"apply_action_{marker}"] = {f"0x{v:02x}": k for v, k in c.most_common(3)}

json.dump(results, open("learn/pfcp_protocol.json", "w"), indent=2)
print("\nSaved learn/pfcp_protocol.json")