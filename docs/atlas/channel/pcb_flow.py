"""Board cell of CH0 (B side + In4) with the current in every track piece, per frame (needs KiCad's pcbnew)."""
import collections, json, math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT / "hardware" / "sim"))
import pcbnew, flow
import kicad2spice as k2s

mm = pcbnew.ToMM
AX = 28.6825                                   # CH0 cell axis (AFE 0.9.0 grid)
BOX = (AX - 8.4, AX + 8.4, 55.5, 88.0)
POWER = {"P15V", "N15V", "P3_3VA", "0"}
LAYERS = {pcbnew.B_Cu: "B", pcbnew.In4_Cu: "In4"}

def inbox(x, y): return BOX[0] <= x <= BOX[1] and BOX[2] <= y <= BOX[3]
K = lambda x, y: (round(x, 3), round(y, 3))

def build(sim):
    b = pcbnew.LoadBoard(str(ROOT / "hardware/AFE/MIRA_AFE.kicad_pcb"))
    pin_net = sim["pin_net"]; F = len(sim["t"])
    nets = collections.defaultdict(flow.Net); sinks = collections.defaultdict(dict)
    pads, fps, tracks, vias = [], [], [], []
    padobj = []
    for f in b.GetFootprints():
        r = f.GetReference()
        x, y = mm(f.GetPosition().x), mm(f.GetPosition().y)
        if r == "J101":
            for p in f.Pads():
                if p.GetNetname() == "/Channels/LINE0" and p.IsOnLayer(pcbnew.B_Cu):
                    padobj.append((p, "LINE0", None, True))
            continue
        if not (inbox(x, y) and f.GetLayer() == pcbnew.B_Cu and r[1:].isdigit() and int(r[1:]) // 100 == 7): continue
        c = f.GetCourtyard(pcbnew.B_CrtYd).BBox()
        fps.append(dict(ref=r, at=(x, y), box=(mm(c.GetLeft()), mm(c.GetTop()), mm(c.GetRight()), mm(c.GetBottom())), value=f.GetValue()))
        for p in f.Pads():
            n = k2s.net_name(p.GetNetname()) if p.GetNetCode() > 0 else None
            key = f"{r}.{p.GetNumber()}"
            padobj.append((p, n, key if key in pin_net else None, False))
    for p, n, key, ext in padobj:
        poly = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(poly, pcbnew.B_Cu, 0, 2000, pcbnew.ERROR_INSIDE)
        o = poly.Outline(0); pts = [(round(mm(o.CPoint(i).x), 3), round(mm(o.CPoint(i).y), 3)) for i in range(o.PointCount())]
        c = (mm(p.GetPosition().x), mm(p.GetPosition().y))
        pads.append(dict(poly=pts, net=n, key=key, at=c))
        if n:
            node = ("pad", key or f"ext{c}")
            nets[n].node(node)
            if key:
                sinks[n][node] = sim["pins"][key]
            if ext or (n in POWER and False): nets[n].edge(node, ("hub", n), 10.0, None)
    def attach(n, pt, layer):
        """node for a track end: pad (B only) or via under it, else the point itself"""
        for p, pn, key, ext in padobj:
            if pn == n and layer == "B" and p.HitTest(pcbnew.VECTOR2I(pcbnew.FromMM(pt[0]), pcbnew.FromMM(pt[1]))):
                return ("pad", key or f"ext{(mm(p.GetPosition().x), mm(p.GetPosition().y))}")
        for v in vias:
            if v["net"] == n and math.dist(v["at"], pt) <= v["d"] / 2 and layer in v["layers"]: return ("via", K(*v["at"]))
        return (layer, K(*pt))
    items = [t.Cast() for t in b.GetTracks()]
    for t in items:
        if t.Type() != pcbnew.PCB_VIA_T: continue
        x, y = mm(t.GetPosition().x), mm(t.GetPosition().y)
        if not inbox(x, y) or t.GetNetCode() <= 0: continue
        micro = t.GetViaType() == pcbnew.VIATYPE_MICROVIA
        lay = {"B", "In4"} if micro else {"B", "In4", "F", "In1"}
        if micro and t.TopLayer() != pcbnew.In4_Cu and t.BottomLayer() != pcbnew.In4_Cu: continue   # F-In1: CH8
        n = k2s.net_name(t.GetNetname())
        vias.append(dict(at=(x, y), d=mm(t.GetWidth(pcbnew.B_Cu)), net=n, micro=micro, layers=lay))
        node = ("via", K(x, y)); nets[n].node(node)
        if not micro and n in POWER: nets[n].edge(node, ("hub", n), 10.0, None)    # through via = the plane
    # vias sitting in pads join the pad
    for v in vias:
        for p, pn, key, ext in padobj:
            if pn == v["net"] and p.HitTest(pcbnew.VECTOR2I(pcbnew.FromMM(v["at"][0]), pcbnew.FromMM(v["at"][1]))):
                nets[v["net"]].edge(("via", K(*v["at"])), ("pad", key or f"ext{(mm(p.GetPosition().x), mm(p.GetPosition().y))}"), 1e3, None)
    ends = collections.Counter()
    for t in items:
        if t.Type() == pcbnew.PCB_VIA_T or t.GetLayer() not in LAYERS or t.GetNetCode() <= 0: continue
        a = (mm(t.GetStart().x), mm(t.GetStart().y)); e = (mm(t.GetEnd().x), mm(t.GetEnd().y))
        if not (inbox(*a) or inbox(*e)): continue
        if not (inbox(*a) and inbox(*e)) and t.GetNetname() != "/Channels/LINE0": continue
        lay = LAYERS[t.GetLayer()]; n = k2s.net_name(t.GetNetname())
        if t.Type() == pcbnew.PCB_ARC_T:
            c = (mm(t.GetCenter().x), mm(t.GetCenter().y)); r = mm(t.GetRadius()); m = (mm(t.GetMid().x), mm(t.GetMid().y))
            a0 = math.atan2(a[1] - c[1], a[0] - c[0]); a1 = math.atan2(e[1] - c[1], e[0] - c[0]); am = math.atan2(m[1] - c[1], m[0] - c[0])
            sw = (a1 - a0) % (2 * math.pi)
            if not ((am - a0) % (2 * math.pi) < sw): sw -= 2 * math.pi
            path = [(round(c[0] + r * math.cos(a0 + sw * k / 8), 3), round(c[1] + r * math.sin(a0 + sw * k / 8), 3)) for k in range(9)]
        else:
            path = [K(*a), K(*e)]
        L = sum(math.dist(p, q) for p, q in zip(path, path[1:]))
        ua, ub = attach(n, a, lay), attach(n, e, lay)
        ends[(n, ua)] += 1; ends[(n, ub)] += 1
        tracks.append(dict(net=n, layer=lay, w=round(mm(t.GetWidth()), 3), path=path, ua=ua, ub=ub, L=L))
    # dangling ends of nets that leave the cell (lines up, DAC bus, clock): they continue to the rest of the card
    for tr in tracks:
        for u in (tr["ua"], tr["ub"]):
            if u[0] in ("B", "In4") and ends[(tr["net"], u)] == 1 and tr["net"] not in POWER:
                nets[tr["net"]].edge(u, ("hub", tr["net"]), 10.0, None)
    for i, tr in enumerate(tracks):
        nets[tr["net"]].edge(tr["ua"], tr["ub"], 1 / (tr["L"] / tr["w"] + 0.05), i)
    for n, net in nets.items():
        for i, cur in net.solve(sinks[n], ref=("hub", n), frames=len(sim["t"])):
            tracks[i]["i"] = cur
    for tr in tracks:
        tr.setdefault("i", [0.0] * F); del tr["ua"], tr["ub"]
    return dict(box=BOX, axis=AX, tracks=tracks, pads=pads, vias=[dict(at=v["at"], d=v["d"], net=v["net"], micro=v["micro"]) for v in vias], footprints=fps)

if __name__ == "__main__":
    sim = json.loads((HERE / "build/sim_step50u.json").read_text())
    r = build(sim); last = len(sim["t"]) - 1
    by = collections.defaultdict(list)
    for t in r["tracks"]: by[t["net"]].append(abs(t["i"][last]))
    print("tracks", len(r["tracks"]), "pads", len(r["pads"]), "vias", len(r["vias"]), "footprints", len(r["footprints"]))
    for n in ("LINE0", "F", "OUT", "P15V", "0", "VSET", "I_FAST0", "IA", "SENSE"):
        v = by.get(n, [0]); print(f"  {n:8s} pieces {len(v):3d}  max |I| {max(v):.3e}")
