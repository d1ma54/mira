"""Traces of the slot signals for the page: drawing geometry from the AFE board and lengths along the copper on every board a signal crosses. Writes lines.json.

python3 lines.py AFE.kicad_pcb Mainboard.kicad_pcb Zynq.kicad_pcb Power.kicad_pcb        (needs pcbnew and shapely)
"""
import collections
import concurrent.futures
import heapq
import json
import math
import re
import sys
from pathlib import Path

import pcbnew
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import substring, unary_union
from shapely.strtree import STRtree

mm = pcbnew.ToMM


def points(t):
    if t.GetClass() == "PCB_ARC":
        c, r = t.GetCenter(), t.GetRadius()
        a0 = math.atan2(t.GetStart().y - c.y, t.GetStart().x - c.x); sw = math.radians(t.GetAngle().AsDegrees()); n = max(3, int(abs(sw) * r / 2e5))
        mid = [((c.x + r * math.cos(a0 + sw * i / n)) / 1e6, (c.y + r * math.sin(a0 + sw * i / n)) / 1e6) for i in range(1, n)]
        return [(t.GetStart().x / 1e6, t.GetStart().y / 1e6), *mid, (t.GetEnd().x / 1e6, t.GetEnd().y / 1e6)]
    s, e = t.GetStart(), t.GetEnd()
    return [(s.x / 1e6, s.y / 1e6), (e.x / 1e6, e.y / 1e6)]


def outline(shape):
    return [(mm(shape.CPoint(k).x), mm(shape.CPoint(k).y)) for k in range(shape.PointCount())]


class Board:
    def __init__(self, path):
        self.b = b = pcbnew.LoadBoard(str(path))
        self.cu = list(b.GetEnabledLayers().CuStack()); self.name = {l: b.GetLayerName(l) for l in self.cu}
        self.pads = collections.defaultdict(list)
        for f in b.GetFootprints():
            for p in f.Pads():
                self.pads[f"{f.GetReference()}.{p.GetNumber()}"].append(p)
        self.tracks = collections.defaultdict(list)
        for t in b.GetTracks():
            self.tracks[t.GetNetname()].append(t)
        gnd = {l: [] for l in self.cu}
        for z in b.Zones():
            if z.GetIsRuleArea() or z.GetNetname() != "GND":
                continue
            for l in self.cu:
                if z.IsOnLayer(l):
                    ps = z.GetFilledPolysList(l)
                    for i in range(ps.OutlineCount()):
                        q = Polygon(outline(ps.Outline(i)), [outline(ps.Hole(i, h)) for h in range(ps.HoleCount(i))]); gnd[l].append(q if q.is_valid else q.buffer(0))
        self.finger = {}                                        # {layer: copper of the edge contacts}: a track inside its own contact is not counted
        self.gnd = {l: STRtree(v) if v else None for l, v in gnd.items()}

    def ground(self, i, pt):
        t = self.gnd[self.cu[i]] if 0 <= i < len(self.cu) else None
        return bool(t) and len(t.query(Point(pt), predicate="intersects")) > 0

    def pad(self, p, l):
        ps = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(ps, l, 0, 5000, pcbnew.ERROR_INSIDE)
        return Polygon(outline(ps.Outline(0)))

    def graph(self, net):
        g = collections.defaultdict(list); nodes = collections.defaultdict(set); key = lambda l, x, y: (l, round(x, 3), round(y, 3))

        def edge(a, c, w, o):
            g[a].append((c, w, o)); g[c].append((a, w, o)); nodes[a[0]].add(a); nodes[c[0]].add(c)
        segs = []
        for t in self.tracks[net]:
            if t.GetClass() == "PCB_VIA":
                x, y = mm(t.GetPosition().x), mm(t.GetPosition().y); ls = [l for l in self.cu if t.IsOnLayer(l)]
                for a, c in zip(ls, ls[1:]):
                    edge(key(a, x, y), key(c, x, y), 1e-4, ("via", x, y))
            else:
                q = points(t); ls = LineString(q); a, c = key(t.GetLayer(), *q[0]), key(t.GetLayer(), *q[-1]); w = mm(t.GetWidth())
                f = mm(t.GetLength()) / ls.length if ls.length > 1e-6 else 1      # an arc is drawn with a few chords but counted at its true length
                edge(a, c, max(ls.length * f, 1e-6), ("run", t.GetLayer(), w, ls, f)); segs.append((t.GetLayer(), ls, a, c, w, f))
        ends = collections.Counter(k for sg in segs for k in sg[2:4]); holes = {k for k, e in g.items() if any(o[0] == "via" for _, _, o in e)}
        for l, ns in list(nodes.items()):                       # a track may end in the middle of another one; the joints inside a chain are left alone, otherwise its corners would be cut
            for nd in list(ns):
                if ends[nd] > 1 and nd not in holes:
                    continue
                for sl, ls, a, c, w, f in segs:
                    if sl == l and nd not in (a, c) and ls.distance(Point(nd[1:])) < w / 2 + .001:
                        d = ls.project(Point(nd[1:]))
                        for end, w1, bit in ((a, d, (0, d)), (c, ls.length - d, (d, ls.length))):
                            edge(nd, end, w1 + 1, ("run", l, w, substring(ls, *bit), f) if w1 > 1e-6 else ("pad",))      # one millimetre extra: a joint is used only where the chain itself does not lead on
        # a pad joins the tracks that end on it, a plated hole joins the layers; four times the distance, so that a track running on to the centre of the pad is followed and counted
        for name, ps in self.pads.items():
            for p in ps:
                if p.GetNetname() != net:
                    continue
                hub = ("pad", name, str(p.GetPosition())); c = (mm(p.GetPosition().x), mm(p.GetPosition().y))
                for l in self.cu:
                    if p.IsOnLayer(l):
                        q = self.pad(p, l).buffer(.005)
                        for nd in list(nodes[l]):
                            if q.intersects(Point(nd[1:])):
                                d = max(4 * math.dist(nd[1:], c), 1e-4); g[nd].append((hub, d, ("pad",))); g[hub].append((nd, d, ("pad",)))
        return g

    def path(self, a, z):
        """length along the copper from pad to pad, layers, vias, longest stretch without ground on a neighbouring layer"""
        net = self.pads[a][0].GetNetname(); g = self.graph(net)
        hubs = lambda name: {k for k in g if k[0] == "pad" and k[1] == name}
        end = hubs(z); dist = {k: 0. for k in hubs(a)}; prev = {}; heap = [(0., i, k) for i, k in enumerate(dist)]; n = len(heap)
        while heap:
            d, _, k = heapq.heappop(heap)
            if k in end:
                break
            if d > dist[k] + 1e-9:
                continue
            for c, w, o in g[k]:
                if d + w < dist.get(c, 1e9) - 1e-9:
                    dist[c] = d + w; prev[c] = (k, o); n += 1; heapq.heappush(heap, (d + w, n, c))
        else:
            return dict(net=net, mm=None)
        length = 0.; layers = collections.Counter(); vias = set(); bare = worst = total_bare = 0.; seq = []
        while k in prev:
            seq.append(prev[k][1]); k = prev[k][0]
        for o in reversed(seq):
            if o[0] == "via":
                vias.add(o[1:])
            if o[0] != "run":
                continue
            _, l, w, ls, f = o
            if l in self.finger:
                ls = ls.difference(self.finger[l])
                if ls.length < 1e-6:
                    continue
            length += ls.length * f; layers[self.name[l]] += ls.length * f; i = self.cu.index(l); m = max(1, int(ls.length / .2))
            for j in range(m):
                pt = ls.interpolate((j + .5) / m, normalized=True).coords[0]
                if self.ground(i - 1, pt) or self.ground(i + 1, pt):
                    bare = 0.
                else:
                    bare += ls.length / m; total_bare += ls.length / m; worst = max(worst, bare)
        return dict(net=net.split("/")[-1], mm=round(length, 2), layers={k: round(v, 1) for k, v in layers.items()}, vias=len(vias), bare=round(worst, 1), bare_all=round(total_bare, 1))


def draw(b, nets, x0, y0):
    """copper of the nets as polylines: {net: [[layer, width, x, y, x, y ...] ...]}, vias as [layer 'via', d, x, y]"""
    out = {}
    for n in nets:
        full = next(k for k in b.tracks if k.split("/")[-1] == n)
        runs = collections.defaultdict(list)
        for t in b.tracks[full]:
            if t.GetClass() == "PCB_VIA":
                continue
            runs[(b.name[t.GetLayer()], round(mm(t.GetWidth()), 2))].append([(round(x - x0, 2), round(y - y0, 2)) for x, y in points(t)])
        res = []
        for (l, w), qs in sorted(runs.items()):                 # chain the pieces that share an end
            qs = [q for q in qs if len(q) > 1]
            while qs:
                q = qs.pop()
                grown = True
                while grown:
                    grown = False
                    for i, r in enumerate(qs):
                        for x, y in ((q, r), (q, r[::-1]), (r, q), (r[::-1], q)):
                            if x[-1] == y[0]:
                                q = x + y[1:]; qs.pop(i); grown = True; break
                        if grown:
                            break
                keep = [q[0]]                                   # drop points on a straight line
                for p, r in zip(q[1:], q[2:] + [None]):
                    if r is None or abs((p[0] - keep[-1][0]) * (r[1] - p[1]) - (p[1] - keep[-1][1]) * (r[0] - p[0])) > 2e-3:
                        keep.append(p)
                res.append([l, w, *[v for p in keep for v in p]])
        out[n] = res
    return out


def planes(b, nets, x0, y0):
    """copper areas of the nets, holes left out: {net: [[layer, x, y ...] ...]}"""
    out = {n: [] for n in nets}
    for z in b.b.Zones():
        if z.GetNetname() in out and not z.GetIsRuleArea():
            for l in b.cu:
                if z.IsOnLayer(l):
                    ps = z.GetFilledPolysList(l)
                    for i in range(ps.OutlineCount()):
                        q = Polygon(outline(ps.Outline(i))).buffer(0)
                        for g in getattr(q, "geoms", [q]):
                            if g.area > 1:
                                out[z.GetNetname()].append([b.name[l], *[round(v, 2) for x, y in list(g.simplify(.08).exterior.coords)[:-1] for v in (x - x0, y - y0)]])
    return out


def spot(b, ref, r):
    """copper of one layer around a part, one shape per net, for the close-up"""
    f = b.b.FindFootprintByReference(ref); l = f.GetLayer(); c = f.GetPosition(); cx, cy = mm(c.x), mm(c.y); x0, y0 = cx - r[0], cy - r[1]
    box = Polygon([(x0, y0), (cx + r[2], y0), (cx + r[2], cy + r[3]), (x0, cy + r[3])]); nets = collections.defaultdict(list); pads = {}; track = []

    def add(ps, net):
        q = unary_union([Polygon(outline(ps.Outline(i)), [outline(ps.Hole(i, h)) for h in range(ps.HoleCount(i))]).buffer(0) for i in range(ps.OutlineCount())]); nets[net].append(q)
        return q
    for z in b.b.Zones():
        if z.IsOnLayer(l) and not z.GetIsRuleArea():
            add(z.GetFilledPolysList(l), z.GetNetname())
    for t in b.b.GetTracks():
        if t.IsOnLayer(l):
            ps = pcbnew.SHAPE_POLY_SET(); t.TransformShapeToPolygon(ps, l, 0, 3000, pcbnew.ERROR_INSIDE); q = add(ps, t.GetNetname())
            if t.GetNetname() == "+15V" and t.GetClass() != "PCB_VIA":
                track.append(q)
    for g in b.b.GetFootprints():
        for p in g.Pads():
            if p.IsOnLayer(l) and p.FlashLayer(l):
                ps = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(ps, l, 0, 3000, pcbnew.ERROR_INSIDE); q = add(ps, p.GetNetname())
                if q.intersects(box):
                    m = q.intersection(box).bounds; pads[f"{g.GetReference()}.{p.GetNumber()}"] = [round((m[0] + m[2]) / 2 - x0, 3), round((m[1] + m[3]) / 2 - y0, 3), round(m[1] - y0, 3)]
                    if g.GetReference() == ref and p.GetNumber() == "1":
                        own = q
    copper = []
    for n, qs in sorted(nets.items()):
        q = unary_union(qs).intersection(box).simplify(.004)
        for g in getattr(q, "geoms", [q]):
            if g.geom_type == "Polygon" and g.area > 1e-3:
                copper.append([n.split("/")[-1], *[[round(v, 3) for x, y in list(ring.coords)[:-1] for v in (x - x0, y - y0)] for ring in (g.exterior, *g.interiors)]])
    return dict(w=round(r[0] + r[2], 3), h=round(r[1] + r[3], 3), gap=round(min(own.distance(t) for t in track), 3), copper=copper, pads=pads)


J = {p["net"].split("/")[-1]: str(p["n"]) for p in json.loads(Path(__file__).with_name("board.json").read_text())["pads"]} | {"PRESENT_N": "259"}      # contacts of the slot; on the card this one is ground
PAIRS = [f"{n}_{s}" for n in ["LINK_CLK", "TRIG", "RX0", "RX1", *[f"TX{i}" for i in range(8)]] for s in "PN"]
SLOW = ["ARM_OK", "FAULT_N", "RESET_N", "SLOT_ID0", "SLOT_ID1", "SLOT_ID2", "I2C_SDA", "I2C_SCL"]


def afe(path):
    afe = Board(path); e = afe.b.GetBoardEdgesBoundingBox(); x0, y0 = mm(e.GetX()), mm(e.GetY()); pads = afe.b.FindFootprintByReference("J101").Pads()
    assert all(J[p.GetNetname().split("/")[-1]] == p.GetNumber() for p in pads if p.GetNetname().split("/")[-1] in PAIRS + SLOW), "board.json is older than the board"
    afe.finger = {l: unary_union([afe.pad(p, l) for p in pads if p.IsOnLayer(l)]) for l in (pcbnew.F_Cu, pcbnew.B_Cu)}      # lengths on the card end at the upper edge of the contact
    ball = {p.GetNetname().split("/")[-1]: p.GetNumber() for p in afe.b.FindFootprintByReference("U201").Pads()}
    A = {n: afe.path(f"J101.{J[n]}", f"U201.{ball[n]}") for n in PAIRS + SLOW}
    for n, p in (("SLOT_ID0", 1), ("SLOT_ID1", 2), ("SLOT_ID2", 3), ("I2C_SDA", 5), ("I2C_SCL", 6)):
        A[n + " EEPROM"] = afe.path(f"J101.{J[n]}", f"U219.{p}")
    for c in range(16):
        for p in (13, 16):
            A[f"LINE{c} {p}"] = afe.path(f"J101.{J[f'LINE{c}']}", f"U{705 + 100 * c}.{p}")
        A[f"LINE{c} R"] = afe.path(f"J101.{J[f'LINE{c}']}", f"R{713 + 100 * c}.1")
    for n, a, z in (("+18V", "J101.122", "FB101.1"), ("+18V 2", "FB101.2", "U106.3"), ("-18V", "J101.125", "FB102.1"), ("-18V 2", "FB102.2", "U107.2")):
        A[n] = afe.path(a, z)
    shown = PAIRS + SLOW + ["Net-(FB101-Pad1)", "Net-(FB102-Pad1)", "Net-(D101-K)", "Net-(D102-A)"]
    parts = {r: [round(mm(f.GetPosition().x) - x0, 2), round(mm(f.GetPosition().y) - y0, 2), *[round(mm(v), 2) for v in (f.GetBoundingBox(False).GetWidth(), f.GetBoundingBox(False).GetHeight())], "B" if f.IsFlipped() else "F"]
             for r in ("U201", "U219", "U202", "J201", "U106", "U107", "U105", "U101", "U102", "U103", "U104", "FB101", "FB102", "FB103", "FB104", "R202", "U301", "U302", "U401", "U501") if (f := afe.b.FindFootprintByReference(r))}
    contacts = {p.GetNumber(): [round(mm(p.GetPosition().x) - x0, 2), round(mm(p.GetPosition().y) - y0, 2)] for p in pads if p.GetNumber().isdigit()}
    return dict(afe=A, draw=draw(afe, shown, x0, y0), planes=planes(afe, ("Net-(FB103-Pad1)", "Net-(FB104-Pad1)"), x0, y0), parts=parts, contacts=contacts, spot=spot(afe, "R1513", (2.0, 2.4, 5.0, 5.4)))


def mainboard(path):
    mb = Board(path); M = {}; other = {p.GetNetname(): f"{r}.{p.GetNumber()}" for r in ("J602", "J601", "J702", "J701", "U702", "U701") for p in mb.b.FindFootprintByReference(r).Pads()}
    for i, j in enumerate(("J101", "J201", "J301", "J401")):
        for n in PAIRS + ["ARM_OK", "FAULT_N", "RESET_N", "PRESENT_N", "I2C_SDA", "I2C_SCL"] + [f"LINE{c}" for c in range(16)]:
            M[f"AFE{i} {n}"] = mb.path(f"{j}.{J[n]}", other[mb.pads[f"{j}.{J[n]}"][0].GetNetname()])
    for n, a, z in (("clock in", "J701.27", "U701.6"), ("trigger in", "J702.28", "U702.6")):
        M[n] = mb.path(a, z)
    return dict(mainboard=M)


def zynq(path):
    zq = Board(path); zb = {p.GetNetname().split("/")[-1]: p.GetNumber() for p in zq.b.FindFootprintByReference("U1").Pads()}; Z = {}
    for r in ("J101", "J102"):
        for p in zq.b.FindFootprintByReference(r).Pads():
            n = p.GetNetname().split("/")[-1]
            if n in zb and re.match(r"AFE\d_|CLK_|TRIG_|ARM_OK|FAULT_N|I2C_", n):
                Z[n] = zq.path(f"{r}.{p.GetNumber()}", f"U1.{zb[n]}")
    return dict(zynq=Z)


def power(path):
    pw = Board(path); return dict(power={"ARM_OK": pw.path("J101.214", "R416.2"), "FAULT_N": pw.path("J101.216", "U404.12")})


def main():
    with concurrent.futures.ProcessPoolExecutor(4) as pool:                 # one process per board
        got = {}
        for f in [pool.submit(job, p) for job, p in zip((afe, mainboard, zynq, power), sys.argv[1:5])]:
            got |= f.result()
    out = {k: got[k] for k in ("afe", "mainboard", "zynq", "power", "draw", "planes", "parts", "contacts", "spot")}
    Path(__file__).with_name("lines.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")).replace('},"', '},\n"'))
    paths = {f"{b} {k}": v for b in ("afe", "mainboard", "zynq", "power") for k, v in out[b].items()}
    print(len(paths), "paths, not joined by tracks:", [k for k, v in paths.items() if v["mm"] is None])


if __name__ == "__main__":
    main()
