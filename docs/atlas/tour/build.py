"""Build the tour page: docs/atlas/tour.html (one file, no external scripts).

    python3 docs/atlas/tour/build.py

One pulse is followed through the channel CH0 step by step (steps.py). For every step the build finds the
real way of the signal: along the wires of the channel sheet and along the tracks of the board cell.
The schematic picture is KiCad's own export; the board is drawn from the board file (needs pcbnew).
"""
import collections, heapq, json, math, re, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT / "hardware" / "sim"))
import sch_geom, steps as S
import kicad2spice as k2s

R2 = lambda p: (round(p[0], 2), round(p[1], 2))
def ch0(path, ref): return len(ref) == 4 and ref[1] == "7"

def dijkstra(adj, src, dst):
    """adj: node -> [(node, cost)]; returns the node list or None"""
    dist = {src: 0.0}; prev = {}; pq = [(0.0, 0, src)]; n = 0
    while pq:
        d, _, u = heapq.heappop(pq)
        if u == dst: break
        if d > dist.get(u, 1e18): continue
        for v, c in adj.get(u, ()):
            nd = d + c
            if nd < dist.get(v, 1e18): dist[v] = nd; prev[v] = u; n += 1; heapq.heappush(pq, (nd, n, v))
    if dst not in dist: return None
    out = [dst]
    while out[-1] != src: out.append(prev[out[-1]])
    return out[::-1]

# ---------------------------------------------------------------- schematic
class Sch:
    def __init__(self):
        g = self.g = sch_geom.load(ROOT / "hardware/AFE/channel.kicad_sch", ch0)
        self.pin, self.parts = {}, {}
        power = set()
        units = collections.Counter(s["ref"] for s in g["symbols"] if s["ref"] and not s["power"])
        for s in g["symbols"]:
            if s["power"]: power |= {R2(p["at"]) for p in s["pins"]}; continue
            if not s["ref"]: continue
            xs = [p["at"][0] for p in s["pins"]] + [s["at"][0]]; ys = [p["at"][1] for p in s["pins"]] + [s["at"][1]]
            m = 1.6 if len(s["pins"]) > 2 else 2.2
            for t in s["texts"]:                              # the reference and the value belong to the part
                w = max(t["n"], len(s["ref"])) * 1.15; x, y = t["at"]
                x0 = x if t["justify"] == "left" else x - w if t["justify"] == "right" else x - w / 2
                if t["vertical"]: xs += [x - 1, x + 1]; ys += [y - w / 2, y + w / 2]
                else: xs += [x0, x0 + w]; ys += [y - 0.4, y + 0.4]
            box = [min(xs) - m, min(ys) - m, max(xs) + m, max(ys) + m]
            name = s["ref"] + (f"#{s['unit']}" if units[s["ref"]] > 1 else "")      # a unit of a multi-unit part: "U704#1"
            self.parts[name] = dict(box=box, value=s["value"])
            for p in s["pins"]: self.pin[f"{s['ref']}.{p['num']}"] = R2(p["at"])
        pts = {R2(a) for a, b in g["wires"]} | {R2(b) for a, b in g["wires"]} | set(self.pin.values()) | power \
            | {R2(l["at"]) for l in g["labels"]} | {R2(j) for j in g["junctions"]}
        self.adj = collections.defaultdict(list)
        for a, b in g["wires"]:
            a, b = R2(a), R2(b)
            on = sorted({p for p in pts if self._on(p, a, b)}, key=lambda p: math.dist(a, p))
            for u, v in zip(on, on[1:]):
                if u != v: self.adj[u].append((v, math.dist(u, v))); self.adj[v].append((u, math.dist(u, v)))
        self.labels = collections.defaultdict(list)
        for l in g["labels"]: self.labels[(l["kind"] != "label", l["name"])].append(R2(l["at"]))
        self.jump = set()
        for (hier, name), ps in self.labels.items():        # same-name labels are one net: the signal jumps
            for u in ps:
                for v in ps:
                    if u != v: self.adj[u].append((v, 40.0)); self.jump.add((u, v))

    @staticmethod
    def _on(p, a, b):
        cr = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        return abs(cr) < 1e-3 and min(a[0], b[0]) - 1e-3 <= p[0] <= max(a[0], b[0]) + 1e-3 and min(a[1], b[1]) - 1e-3 <= p[1] <= max(a[1], b[1]) + 1e-3

    def point(self, key, near=None):
        """a pin, or a sheet label: of several labels with one name, the one nearest to the pin `near`"""
        if ":" not in key: return self.pin[key]
        ps = self.labels[(key.startswith("hlabel:"), key.split(":")[1])]
        return min(ps, key=lambda p: math.dist(p, self.pin[near])) if near else ps[0]

    def chain(self, pins):
        """runs (polylines) of the hop; a new run starts after a label jump"""
        pt = [self.point(p, next((q for q in (pins[i + 1:i + 2] + pins[max(0, i - 1):i]) if ":" not in q), None)) for i, p in enumerate(pins)]
        runs = [[pt[0]]]
        for (a, pa), (b, pb) in zip(zip(pins, pt), zip(pins[1:], pt[1:])):
            if a.split(".")[0] == b.split(".")[0] and ":" not in a: runs[-1].append(pb); continue
            path = dijkstra(self.adj, pa, pb)
            if path is None: raise SystemExit(f"schematic: no way {a} -> {b}")
            for u, v in zip(path, path[1:]):
                if (u, v) in self.jump: runs.append([v])
                else: runs[-1].append(v)
        return [r for r in runs if len(r) > 1]

# ---------------------------------------------------------------- board
import pcbnew
mm = pcbnew.ToMM
AX = 30.825                                    # CH0 cell axis (AFE 0.9.2 grid, pitch 16.0)
BOX = (AX - 8.4, 57.5, AX + 8.4, 84.5)
LAY = {pcbnew.B_Cu: "B", pcbnew.In6_Cu: "In6"}
LINE = "/Channels/LINE0"

class Pcb:
    def __init__(self):
        b = self.b = pcbnew.LoadBoard(str(ROOT / "hardware/AFE/MIRA_AFE.kicad_pcb"))
        inbox = lambda x, y: BOX[0] <= x <= BOX[2] and BOX[1] <= y <= BOX[3]
        self.fps, self.pads, self.pad = [], [], {}
        for f in b.GetFootprints():
            r = f.GetReference(); x, y = mm(f.GetPosition().x), mm(f.GetPosition().y)
            if r == "J101":                                   # the slot connector: the pad where the line leaves the card
                for p in f.Pads():
                    if p.GetNetname() == LINE and p.IsOnLayer(pcbnew.B_Cu):
                        bb = p.GetBoundingBox(); box = [round(mm(v), 3) for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom())]
                        pts = [[box[0], box[1]], [box[2], box[1]], [box[2], box[3]], [box[0], box[3]]]
                        self.fps.append(dict(ref="J101", box=box, slot=True)); self.pads.append(dict(key="J101.LINE", ref="J101", poly=pts))
                        self.pad["J101.LINE"] = dict(at=(mm(p.GetPosition().x), mm(p.GetPosition().y)), obj=p, net=LINE)
                continue
            if not (inbox(x, y) and f.GetLayer() == pcbnew.B_Cu and r[1:].isdigit() and int(r[1:]) // 100 == 7): continue
            c = f.GetCourtyard(pcbnew.B_CrtYd).BBox()
            self.fps.append(dict(ref=r, box=[round(mm(v), 3) for v in (c.GetLeft(), c.GetTop(), c.GetRight(), c.GetBottom())]))
            for p in f.Pads():
                poly = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(poly, pcbnew.B_Cu, 0, 2000, pcbnew.ERROR_INSIDE)
                o = poly.Outline(0); pts = [[round(mm(o.CPoint(i).x), 3), round(mm(o.CPoint(i).y), 3)] for i in range(o.PointCount())]
                key = f"{r}.{p.GetNumber()}"; at = (mm(p.GetPosition().x), mm(p.GetPosition().y))
                self.pads.append(dict(key=key, ref=r, poly=pts)); self.pad[key] = dict(at=at, obj=p, net=p.GetNetname())
        self.tracks, self.vias = [], []
        for t in b.GetTracks():
            t = t.Cast()
            if t.GetNetCode() <= 0: continue
            if t.Type() == pcbnew.PCB_VIA_T:
                x, y = mm(t.GetPosition().x), mm(t.GetPosition().y)
                lays = {LAY[l] for l in LAY if t.IsOnLayer(l)}
                if inbox(x, y) and lays: self.vias.append(dict(at=(x, y), d=mm(t.GetWidth(pcbnew.B_Cu)), net=t.GetNetname(), lays=lays))
                continue
            if t.GetLayer() not in LAY: continue
            a = (mm(t.GetStart().x), mm(t.GetStart().y)); e = (mm(t.GetEnd().x), mm(t.GetEnd().y))
            if not (inbox(*a) and inbox(*e)) and t.GetNetname() != LINE: continue
            if t.Type() == pcbnew.PCB_ARC_T:
                c = (mm(t.GetCenter().x), mm(t.GetCenter().y)); r = mm(t.GetRadius()); m = (mm(t.GetMid().x), mm(t.GetMid().y))
                a0 = math.atan2(a[1] - c[1], a[0] - c[0]); a1 = math.atan2(e[1] - c[1], e[0] - c[0]); am = math.atan2(m[1] - c[1], m[0] - c[0])
                sw = (a1 - a0) % (2 * math.pi)
                if not ((am - a0) % (2 * math.pi) < sw): sw -= 2 * math.pi
                path = [a] + [(c[0] + r * math.cos(a0 + sw * k / 8), c[1] + r * math.sin(a0 + sw * k / 8)) for k in range(1, 8)] + [e]
            else: path = [a, e]
            self.tracks.append(dict(net=t.GetNetname(), layer=LAY[t.GetLayer()], w=round(mm(t.GetWidth()), 3), path=path))
        self._graphs = {}

    def graph(self, net):
        """nodes: ('pad', key) and (layer, i); tracks are split where another track of the net touches them"""
        if net in self._graphs: return self._graphs[net]
        segs = [(t["layer"], p, q) for t in self.tracks if t["net"] == net for p, q in zip(t["path"], t["path"][1:])]
        vias = [v for v in self.vias if v["net"] == net]
        nodes = collections.defaultdict(list)                 # layer -> [point]
        def node(layer, p):
            for i, q in enumerate(nodes[layer]):
                if math.dist(p, q) < 0.012: return (layer, i)
            nodes[layer].append(p); return (layer, len(nodes[layer]) - 1)
        adj = collections.defaultdict(list)
        def link(u, v, c):
            if u != v: adj[u].append((v, c)); adj[v].append((u, c))
        ends = collections.defaultdict(list)
        for l, p, q in segs: ends[l] += [p, q]
        for v in vias:
            for l in v["lays"]: ends[l].append(v["at"])
        for l, p, q in segs:
            L = math.dist(p, q)
            if L < 1e-6: continue
            on = []
            for e in ends[l]:
                t = ((e[0] - p[0]) * (q[0] - p[0]) + (e[1] - p[1]) * (q[1] - p[1])) / L / L
                if -1e-6 <= t <= 1 + 1e-6 and math.dist(e, (p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1]))) < 0.012: on.append((t, e))
            on.sort()
            for (t0, u), (t1, v) in zip(on, on[1:]): link(node(l, u), node(l, v), math.dist(u, v))
        for v in vias:
            ls = sorted(v["lays"])
            for l in ls[1:]: link(node(ls[0], v["at"]), node(l, v["at"]), 0.3)
            for l in ls:                                       # a track ending inside the via barrel
                for i, q in enumerate(nodes[l]):
                    if math.dist(q, v["at"]) <= v["d"] / 2: link((l, i), node(l, v["at"]), math.dist(q, v["at"]))
        for key, pd in self.pad.items():
            if pd["net"] != net: continue
            for i, q in enumerate(nodes["B"]):
                if pd["obj"].HitTest(pcbnew.VECTOR2I(pcbnew.FromMM(q[0]), pcbnew.FromMM(q[1]))): link(("pad", key), ("B", i), math.dist(q, pd["at"]))
        self._graphs[net] = (adj, nodes)
        return adj, nodes

    def chain(self, pins):
        """runs [(layer, polyline)] of the hop on the board; None when the net is not routed yet"""
        runs = []
        def add(layer, p):
            p = [round(p[0], 3), round(p[1], 3)]
            if runs and runs[-1][0] == layer:
                if runs[-1][1][-1] != p: runs[-1][1].append(p)
            else: runs.append((layer, ([runs[-1][1][-1]] if runs else []) + [p]))
        pins = [p for p in pins if ":" not in p]
        if len(pins) < 2: return None
        add("B", self.pad[pins[0]]["at"])
        for a, b in zip(pins, pins[1:]):
            if a.split(".")[0] == b.split(".")[0]: add("B", self.pad[b]["at"]); continue
            net = self.pad[a]["net"]
            if self.pad[b]["net"] != net: raise SystemExit(f"board: {a} and {b} are on different nets")
            adj, nodes = self.graph(net)
            path = dijkstra(adj, ("pad", a), ("pad", b))
            if path is None: return None
            for u in path[1:-1]:                              # the way may pass through a pad of another part
                if u[0] == "pad": add("B", self.pad[u[1]]["at"])
                else: add(u[0], nodes[u[0]][u[1]])
            add("B", self.pad[b]["at"])
        return [dict(l=l, p=p) for l, p in runs if len(p) > 1]

# ---------------------------------------------------------------- page
def schematic_svg():
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["kicad-cli", "sch", "export", "svg", "--black-and-white", "--no-background-color", "--exclude-drawing-sheet",
                        "-o", d, str(ROOT / "hardware/AFE/MIRA_AFE.kicad_sch")], check=True, capture_output=True)
        s = (Path(d) / "MIRA_AFE-Channels-CH0.svg").read_text()
    vb = re.search(r'viewBox="([^"]+)"', s).group(1)
    s = s[s.index(">", s.index("<svg")) + 1:s.rindex("</svg>")]
    s = re.sub(r"<title>.*?</title>|<desc>.*?</desc>", "", s, flags=re.S)
    s = re.sub(r"<text[^>]*>.*?</text>", "", s, flags=re.S)        # invisible search text
    s = re.sub(r"(\d+\.\d{2})\d+", r"\1", s)
    s = re.sub(r"\n\s*", " ", s)
    return s, [float(v) for v in vb.split()]

def bbox(boxes, pad):
    return [min(b[0] for b in boxes) - pad, min(b[1] for b in boxes) - pad, max(b[2] for b in boxes) + pad, max(b[3] for b in boxes) + pad]

def main():
    sch, pcb = Sch(), Pcb()
    nl = k2s.load("hardware/AFE/MIRA_AFE.kicad_sch")
    fp = {f["ref"]: f for f in pcb.fps}
    steps = []
    for st in S.STEPS:
        hops = []; spts = []; ppts = []
        for h in st["hops"]:
            bp = h.get("pcb", h["pins"])
            sr = sch.chain(h.get("sch", h["pins"])) + h.get("more", []); pr = pcb.chain(bp)
            end = [p for p in bp if ":" not in p]
            hops.append(dict(g=h["g"], sch=sr, pcb=pr, pads=end, cur=bool(h.get("cur"))))
            spts += [p for r in sr for p in r]; ppts += [p for r in (pr or []) for p in r["p"]]
        refs = list(dict.fromkeys(r.split("#")[0] for r in st["parts"])) + st.get("pcbparts", [])
        sb = bbox([sch.parts[r]["box"] for r in st["parts"]] + [[p[0], p[1], p[0], p[1]] for p in spts] + st.get("room", []), 9)
        pb = bbox([fp[r]["box"] for r in refs] + [[p[0], p[1], p[0], p[1]] for p in ppts], 1.6)
        for box, least in ((sb, 95.0), (pb, 10.0)):            # never closer than this: one part alone says nothing
            d = (least - (box[2] - box[0])) / 2
            if d > 0: box[0] -= d; box[2] += d
        chips = [dict(g=c["g"], v=c["v"], on=c.get("on"), side=c.get("side", 1), sch=sch.point(c["at"]),
                      pcb=None if ":" in c["at"] or c.get("pcb") is False else fp[c["at"].split(".")[0]]["box"]) for c in st["chips"]]
        if chips: pb[0] -= 1.6; pb[2] += 1.6
        steps.append(dict(id=st["id"], title=st["title"], short=st["short"], cell=bool(st.get("cell")), refs=refs, text=st["text"], big=st["big"], sub=st["sub"], parts=st["parts"],
                          hops=hops, chips=chips, sview=sb, pview=pb))
        print(f"  {st['id']:5s} hops {len(hops)}  routed on board {sum(1 for h in hops if h['pcb'])}")
    svg, vb = schematic_svg()
    v = lambda r: k2s.parse_value(nl[r].value)[0]
    def human(val):                                   # "16.9k 1%" -> "16,9 кОм · 1 %"
        m = re.match(r"([\d.]+)([kM]?)\s*([\d.]+)%$", val)
        if not m: return val
        return f"{m.group(1)} {dict(k='кОм', M='МОм').get(m.group(2), 'Ом')} · {m.group(3)} %".replace(".", ",")
    cards = {r: dict(c, nums=[[a, b.replace("{value}", human(nl[r].value))] for a, b in c["nums"]]) for r, c in S.CARDS.items() if c}
    board = pcb.b.GetBoardEdgesBoundingBox()
    ver = json.loads((ROOT / "hardware/AFE/MIRA_AFE.kicad_pro").read_text()).get("text_variables", {}).get("VERSION", "")
    data = dict(
        version=ver, steps=steps, later=S.LATER, cards=cards,
        ctx=dict(rng=[v("R708"), v("R709"), v("R710"), v("R711") + v("R719")], ron_rng=125.0, ron_line=120.0, rset=v("R701"), ra=v("R702"), rb=v("R703"), rin_n=v("R704"), rf_n=v("R705"), rin_p=v("R706"), rf_p=v("R707")),
        sch=dict(vb=vb, parts={r: p["box"] for r, p in sch.parts.items()}),
        pcb=dict(box=BOX, board=[round(mm(x), 2) for x in (board.GetLeft(), board.GetTop(), board.GetRight(), board.GetBottom())],
                 fps=pcb.fps, pads=pcb.pads,
                 tracks=[dict(l=t["layer"], w=t["w"], p=[[round(x, 3), round(y, 3)] for x, y in t["path"]]) for t in pcb.tracks],
                 vias=[dict(at=[round(x, 3) for x in vv["at"]], d=round(vv["d"], 3)) for vv in pcb.vias]))
    page = (HERE / "page.html").read_text()
    page = page.replace("/*DATA*/", json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")).replace("<!--SCHSVG-->", svg).replace("{VERSION}", ver)
    out = HERE.parent / "tour.html"; out.write_text(page)
    print("written", out, f"{out.stat().st_size / 1e6:.2f} MB")

if __name__ == "__main__":
    main()
