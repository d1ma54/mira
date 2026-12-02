"""Schematic of CH0 with the current in every wire piece, per frame."""
import collections, json, math, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT / "hardware" / "sim"))
import sch_geom, flow, kicad2spice as k2s

R = lambda p: (round(p[0], 2), round(p[1], 2))

def ch0(path, ref): return len(ref) == 4 and ref[1] == "7"

def on_seg(p, a, b):
    cr = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
    return abs(cr) < 1e-3 and min(a[0], b[0]) - 1e-3 <= p[0] <= max(a[0], b[0]) + 1e-3 and min(a[1], b[1]) - 1e-3 <= p[1] <= max(a[1], b[1]) + 1e-3

def build(sim):
    g = sch_geom.load(ROOT / "hardware/AFE/channel.kicad_sch", ch0)
    pin_net = sim["pin_net"]
    # attachment points
    pins = []                                   # (point, ref.pin, spice net) for real parts
    hubs = []                                   # (point, spice net) for power symbols and labels
    for s in g["symbols"]:
        if s["power"]:
            hubs += [(R(p["at"]), k2s.net_name(s["value"])) for p in s["pins"]]
        elif s["ref"]:
            for p in s["pins"]:
                key = f"{s['ref']}.{p['num']}"
                if key in pin_net: pins.append((R(p["at"]), key, pin_net[key]))
    for l in g["labels"]:
        hubs.append((R(l["at"]), None, ))
    pts = {R(a) for a, b in g["wires"]} | {R(b) for a, b in g["wires"]} | {p for p, *_ in pins} | {h[0] for h in hubs} | {R(j) for j in g["junctions"]}
    # split wires at every point lying on them
    pieces = []
    for a, b in g["wires"]:
        a, b = R(a), R(b); L = math.dist(a, b)
        on = sorted({p for p in pts if on_seg(p, a, b)}, key=lambda p: math.dist(a, p))
        for u, v in zip(on, on[1:]):
            if u != v: pieces.append((u, v))
    # islands of wire pieces, so each label/power hub gets the island's net
    par = {}
    def f(x):
        while par.setdefault(x, x) != x: par[x] = par[par[x]]; x = par[x]
        return x
    for u, v in pieces: par[f(u)] = f(v)
    for p, *_ in pins: f(p)
    for h in hubs: f(h[0])
    island_net = {}
    for p, key, n in pins: island_net.setdefault(f(p), n)
    nets = collections.defaultdict(flow.Net); sinks = collections.defaultdict(dict)
    for u, v in pieces:
        n = island_net.get(f(u))
        if n: nets[n].edge(u, v, 1 / (math.dist(u, v) + 0.1), (u, v))
    for p, key, n in pins:
        nets[n].node(p); sinks[n].setdefault(p, [0.0] * len(sim["t"]))
        sinks[n][p] = [x + y for x, y in zip(sinks[n][p], sim["pins"][key])]
    for h in hubs:
        n = island_net.get(f(h[0])) or h[1]
        if n: nets[n].edge(h[0], ("hub", n), 10.0, None)
    out = []
    for n, net in nets.items():
        for (u, v), cur in net.solve(sinks[n], ref=("hub", n), frames=len(sim["t"])):
            out.append(dict(net=n, a=u, b=v, i=cur))
    labels = [dict(name=l["name"], kind=l["kind"], at=l["at"]) for l in g["labels"]]
    return dict(segments=out, pins=[dict(at=p, key=k, net=n) for p, k, n in pins], labels=labels)

if __name__ == "__main__":
    sim = json.loads((HERE / "build/sim_step50u.json").read_text())
    r = build(sim)
    last = len(sim["t"]) - 1
    by = collections.defaultdict(list)
    for s in r["segments"]: by[s["net"]].append(abs(s["i"][last]))
    print("segments", len(r["segments"]))
    for n in ("LINE0", "F", "OUT", "P15V", "0", "VSET", "I_FAST0", "IA"):
        v = by.get(n, [0]); print(f"  {n:8s} pieces {len(v):3d}  max |I| {max(v):.3e}  min {min(v):.3e}")
