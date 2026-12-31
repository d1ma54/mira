"""«Путь по плате» as a picture: which copper a supply really takes from its source to every pin of a step. Read by nets.py (pack), drawn by way.js.

The way is searched through the copper itself (tracks, areas, pads and vias of the net on a grid of 0.1 mm, all layers) and keeps to the middle of it, so nothing here is
drawn by hand: a changed board gives a changed way, and a part that no copper reaches stops the build.

`build(copper)` -> {walk: {step or "step:group": [roads of channel 0, … 15] or [one for all]}}. A road:
v volts, s the part it starts at, P its parts, g legs [net, from, parts], a {part: how far along the way}, r runs [layer, how far, index of net, parts behind it, 1 = only a branch, x, y, …],
w vias [x, y, layer, layer, 1 = on the way]. Lengths in 0.01 mm."""
import collections
import concurrent.futures as cf
import functools
import hashlib
import heapq
import json
import math
import os
import re
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import walks
import why

MAIN_TOO = set()                             # small parts that count as a goal by themselves (current sensors)
HOP, MAIN = 90, "UFLYJQT"                  # what a via costs; the parts that count as a goal, the rest is served on the way
V18, M18, V5, V33 = (f"Net-(FB10{k}-Pad1)" for k in (1, 2, 3, 4))
SUPPLY = {V18, M18, V5, V33, "Net-(D101-K)", "Net-(D102-A)", "Net-(D105-K)", "+15V", "Net-(U107-VOUT)", "-15V", "+5V", "/Precise ADCs/AVCC_A", "/Precise ADCs/AVCC_B", "+1V1", "+1V8", "Net-(D410-K2)",
          "Net-(C468-Pad1)", "Net-(D510-K2)", "Net-(C568-Pad1)", "+3V3", "+2V5", "Net-(C210-Pad1)", "+2V8", "+3.3VA"}
# step: (source, its net, what it is called on the page); its groups take the same way
FROM = {"+15 В": ("U106", "Net-(D105-K)", "+15 В"), "−15 В": ("U107", "Net-(U107-VOUT)", "−15 В"), "+5 В после бусины": ("FB103", "+5V", "+5 В"), "1,1 В для ядра ПЛИС": ("L101", "+1V1", "1,1 В"),
        "1,8 В для осциллографа": ("L102", "+1V8", "1,8 В"), "+3,3 В после бусины": ("FB104", "+3V3", "+3,3 В"), "2,5 В для быстрых пар": ("U103", "+2V5", "2,5 В"),
        "2,8 В для усилителей осциллографа": ("U104", "+2V8", "2,8 В"), "3,3 В только для ЦАП": ("U105", "+3.3VA", "3,3 В")}
# ways that are written down: (source, net, name, parts in order, parts the way goes through)
OWN = {"Четыре шины из слота": [("J101", V18, "+18 В", "FB101", ""), ("J101", M18, "−18 В", "FB102", ""), ("J101", V5, "+5 В", "FB103", ""), ("J101", V33, "+3,3 В", "FB104", "")],
       "Как держатся +15 В": [("U106", "Net-(D105-K)", "+15 В", "R120 C152 R121 U106", "R120")], "Как держатся −15 В": [("U107", "Net-(U107-VOUT)", "−15 В", "R130 C162 R131 U107", "R130")],
       "Чтобы ±15 В не звенели": [("U106", "Net-(D105-K)", "+15 В", "R122 C155 R123", "R122"), ("U107", "Net-(U107-VOUT)", "−15 В", "R133 R132 C165", "R133 R132")],
       "Кто включает преобразователи": [("R110", "Net-(U101-EN)", "сигнал «работай»", "U101", ""), ("R113", "Net-(U102-EN)", "сигнал «работай»", "U102", "")],
       "Как 5 В становятся ниже": [("U101", "Net-(U101-SW)", "толчки", "L101", ""), ("U102", "Net-(U102-SW)", "толчки", "L102", "")],
       "Как держатся 1,1 и 1,8 В": [("L101", "+1V1", "1,1 В", "R111 R112 U101", "R111"), ("L102", "+1V8", "1,8 В", "R114 R115 U102", "R114")]}
PM18 = {"+18 В": ("FB101", "Net-(D101-K)", "+18 В"), "−18 В": ("FB102", "Net-(D102-A)", "−18 В")}
SERIES = {"R123", "R133"}                   # resistors in the line of a supply: the way goes on behind them
WITHOUT = {"Земля"}                        # the ground is a whole layer: nothing to follow


class Copper:
    """the copper of the board as grids, one net at a time"""
    def __init__(self, c):
        self.c, self.w, self.h, self.n = c, int(c["w"] / 10) + 2, int(c["h"] / 10) + 2, len(c["layers"])
        self.ref = [p[0] for p in c["parts"]]; self.net = collections.defaultdict(lambda: collections.defaultdict(list))
        for n, L in c["pads"].items():
            for q in L:
                self.net[self.ref[q[0]]][n].append(q)

    @functools.lru_cache(4)
    def grid(self, net):
        c, w, h = self.c, self.w, self.h; im = [Image.new("1", (w, h)) for _ in range(self.n)]; dr = [ImageDraw.Draw(i) for i in im]; hop = {}
        pts = lambda p: [(p[i] / 10, p[i + 1] / 10) for i in range(0, len(p), 2)]
        for a in c["areas"].get(net, []) + c["drops"].get(net, []):
            m = Image.new("1", (w, h)); d = ImageDraw.Draw(m); d.polygon(pts(a[1]), fill=1)
            for hole in a[2:]:
                d.polygon(pts(hole), fill=0)
            im[a[0]].paste(1, (0, 0), m)
        for t in c["tracks"].get(net, []):
            r = max(2, round(t[1] / 10)); q = pts(t[3]); dr[t[0]].line(q, fill=1, width=r, joint="curve")
            for x, y in q:
                dr[t[0]].ellipse((x - r / 2, y - r / 2, x + r / 2, y + r / 2), fill=1)
        for p in c["pads"].get(net, []):
            for l in range(self.n) if p[8] < 0 else [p[8]]:
                dr[l].rectangle(((p[2] - p[4] / 2) / 10, (p[3] - p[5] / 2) / 10, (p[2] + p[4] / 2) / 10, (p[3] + p[5] / 2) / 10), fill=1)
        for x, y, d, a, b in c["vias"].get(net, []):
            for l in range(a, b + 1):
                r = d / 20; dr[l].ellipse((x / 10 - r, y / 10 - r, x / 10 + r, y / 10 + r), fill=1)
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    hop.setdefault((round(x / 10) + i, round(y / 10) + j), (a, b))
            hop[round(x / 10), round(y / 10)] = (a, b)
        for p in c["pads"].get(net, []):
            if p[8] < 0:
                hop[round(p[2] / 10), round(p[3] / 10)] = (0, self.n - 1)
        M = np.array([np.array(i) for i in im]); deep = np.zeros(M.shape, np.int16); e = M.copy()              # how far the edge of the copper is
        for _ in range(14):
            deep += e; f = e.copy(); f[:, 1:] &= e[:, :-1]; f[:, :-1] &= e[:, 1:]; f[:, :, 1:] &= e[:, :, :-1]; f[:, :, :-1] &= e[:, :, 1:]; e = f
        return M, 1 + 6 / np.maximum(deep, 1), hop

    def cells(self, net, r):
        return [(max(q[8], 0), min(self.h - 1, round(q[3] / 10)), min(self.w - 1, round(q[2] / 10))) for q in self.net[r][net]] if net in self.net[r] else []

    @functools.lru_cache(8)
    def flood(self, net, src):
        M, cost, hop = self.grid(net); dist, par, Q, done = {}, {}, [], set()
        for c in self.cells(net, src):
            dist[c] = 0; par[c] = None; heapq.heappush(Q, (0, c))
        assert Q, (net, src); near = [(a, b, math.hypot(a, b)) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b]; M = M.tolist(); cost = cost.tolist(); far = 1e18
        while Q:
            d, c = heapq.heappop(Q)
            if c in done:
                continue
            done.add(c); l, y, x = c; Ml, Cl = M[l], cost[l]
            for a, b, w in near:
                v, u = y + a, x + b
                if 0 <= v < self.h and 0 <= u < self.w and Ml[v][u]:
                    e = d + w * Cl[v][u]; n = (l, v, u)
                    if e < dist.get(n, far):
                        dist[n] = e; par[n] = c; heapq.heappush(Q, (e, n))
            q = hop.get((x, y))
            if q and q[0] <= l <= q[1]:
                for k in range(q[0], q[1] + 1):
                    n = (k, y, x); e = d + HOP
                    if k != l and e < dist.get(n, far):
                        dist[n] = e; par[n] = c; heapq.heappush(Q, (e, n))
        return dist, par

    def way(self, net, src, parts, off=0, main=None):
        """the tree from the source to all pins of the parts; `hot` = on the way to a part that counts"""
        dist, par = self.flood(net, src); goal = {r: self.cells(net, r) for r in parts if r != src}; goal = {r: g for r, g in goal.items() if g}
        every = main is None and not any(r[0] in MAIN or r in MAIN_TOO for r in goal); hot_ = lambda r: r in main if main is not None else every or r[0] in MAIN or r in MAIN_TOO
        own = collections.defaultdict(set); end = collections.defaultdict(list); kids = collections.defaultdict(set); hot, at, todo, roots = set(), {}, [], set()
        for r, g in goal.items():
            for c in g:
                own[c].add(r)
            g = sorted((c for c in g if c in dist), key=dist.get); assert g, ("no copper leads to", r, net); m = hot_(r); at[r] = off + dist[g[0]]
            todo += [(not m, dist[g[0]], g[0], r, m)] + [(True, dist[c], c, None, False) for c in g[1:]]
        for _, _, c, r, m in sorted(todo, key=lambda t: t[:3]):
            if r:
                end[c].append(r)
            while True:
                if m:
                    hot.add(c)
                p = par[c]
                if not p:
                    roots.add(c); break
                kids[p].add(c); c = p

        def behind(c):
            S, R = [c], set()
            while S:
                q = S.pop(); R |= set(end.get(q, ())) | own.get(q, set()); S += kids.get(q, ())
            return sorted(R)
        runs, vias, st = [], [], list(roots)
        while st:
            c = st.pop()
            for k in kids.get(c, ()):
                P, h = [c, k], k in hot
                if k[0] != c[0]:
                    vias.append([c[2] * 10, c[1] * 10, c[0], k[0], int(h)]); st.append(k); continue
                while len(kids.get(k, ())) == 1 and k not in end:
                    n = next(iter(kids[k]))
                    if n[0] != k[0] or (n in hot) != h:
                        break
                    P.append(n); k = n
                runs.append((c[0], round(off + dist[c]), net, behind(k), int(not h), [v * 10 for q in thin([(q[2], q[1]) for q in P], 1.6 if c[0] in (0, self.n - 1) else 3) for v in q])); st.append(k)
        return at, runs, vias, [[c[2] * 10, c[1] * 10] for c in roots if c in hot]

    def road(self, src, net, volts, parts, local=False, through=()):
        """legs through beads, chokes and the parts in `through`. local: every part is a goal"""
        parts = [p for p in parts if p != src or local]; legs, todo, seen = [], [(src, net)], set()
        while todo:
            s, n = todo.pop(0)
            if (s, n) in seen:
                continue
            seen.add((s, n)); on = [p for p in parts if n in self.net[p] and p != s]
            if on:
                legs.append([n, s, on])
                for p in on:
                    if p[:2] == "FB" or p[0] == "L" or p in SERIES or p in through:
                        todo += [(p, m) for m in self.net[p] if m not in (n, "GND") and (m in SUPPLY or p in through) and m not in [q[0] for q in legs]]
        at, via, runs, vias, roots = {}, {}, [], [], []
        for n, s, on in legs:
            a, r, v, o = self.way(n, s, on, at.get(s, 0), on if local else None)
            if s in at:                    # through the part itself, from pin to pin
                p = self.net[s][via[s]][0]; q = max(self.net[s][n], key=lambda q: q[4] * q[5]); runs.append((max(q[8], 0), round(at[s]), n, on, 0, [p[2], p[3], q[2], q[3]]))
            else:
                roots += o
            for p, d in a.items():
                if p not in at:
                    at[p] = d; via[p] = n
            runs += r; vias += v
        assert set(parts) <= set(at) | {src}, ("no way to", set(parts) - set(at), src)
        P = [src] + [p for p in parts if p != src]; N = [q[0] for q in legs]
        return dict(v=volts, s=src, P=P, g=[[n, P.index(s), [P.index(p) for p in on]] for n, s, on in legs], a={P.index(p): round(d) for p, d in at.items()}, o=roots[:1],
                    r=[[l, d, N.index(n), [P.index(p) for p in al if p in P], t, *p] for l, d, n, al, t, p in sorted(runs, key=lambda r: r[1])], w=vias)


def thin(P, e):
    if len(P) < 3:
        return P
    (x0, y0), (x1, y1) = P[0], P[-1]; n = math.hypot(x1 - x0, y1 - y0)
    D = [abs((x1 - x0) * (y0 - y) - (x0 - x) * (y1 - y0)) / n if n > 1 else math.hypot(x - x0, y - y0) for x, y in P]; i = max(range(len(P)), key=D.__getitem__)
    return [P[0], P[-1]] if D[i] <= e else thin(P[:i + 1], e)[:-1] + thin(P[i:], e)


def spec(steps):
    """what to draw: [(key, channel, number of the road, arguments of road)]"""
    out = []
    for i, t in enumerate(steps):
        if t in WITHOUT:
            continue
        if t in OWN:
            out += [(str(i), 0, k, (s, n, v, p.split(), True, tuple(a.split()))) for k, (s, n, v, p, a) in enumerate(OWN[t])]; continue
        heads = {r for _, r in why.CHANNELS["power"].get(t, [])}
        to = lambda r, c: re.sub(r"\d+$", lambda m: str(int(m[0]) + 100 * c), r) if re.fullmatch(r"[A-Z]+7\d\d", r) else walks.shift(r, c) if r in heads else r
        groups = [(n, p.split()) for n, _, p in why.PARTS["power"][t]]; every = [p for _, g in groups for p in g]
        for key, parts, first, way in [(str(i), every, False, None)] + [(f"{i}:{j}", g, j == 0 and t in ("+15 В", "−15 В"), PM18.get(n)) for j, (n, g) in enumerate(groups)]:
            for r, s in (("R123", "+15 В"), ("R133", "−15 В")):                   # everything behind the regulator is reached through its resistor
                parts = [r] + parts if t == s and r not in parts else parts
            roads = [PM18["+18 В"], PM18["−18 В"]] if t == "±18 В после бусин" and not way else [way or FROM[t]]
            for bead, d in (("FB401", "D410"), ("FB501", "D510")):            # the bead before the diodes belongs to the group of the ADC, the way goes through it
                parts = [bead] + parts if d in parts and bead not in parts else parts
            for c in range(16) if any(to(p, 1) != p for p in parts) else [0]:
                for k, (s, n, v) in enumerate(roads):
                    out.append((key, c, k, (s, n, v, [to(p, c) for p in parts if len(roads) == 1 or (p in groups[k][1])], first, ())))
    return out


BOARD = None


def _start(c):
    global BOARD
    BOARD = Copper(c)


def _group(jobs):
    return [(key, c, k, BOARD.road(*a)) for key, c, k, a in jobs]


def build(c, routes):
    """the ways of the supplies: the steps of the walk «Питание»"""
    return {"power": search(c, spec([s["t"][0] if isinstance(s["t"], (list, tuple)) else s["t"] for s in routes["power"]["steps"]]))}


def search(c, jobs):
    """the search takes a quarter of a minute, so its answer for exactly this copper, these steps and this program is kept in the temporary folder"""
    part = {k: c[k] for k in ("w", "h", "layers", "parts", "pads", "areas", "drops", "tracks", "vias")}
    key = hashlib.sha256(json.dumps([part, jobs, sorted(SUPPLY), sorted(SERIES), Path(__file__).read_text()], sort_keys=True).encode()).hexdigest()[:20]; kept = Path(tempfile.gettempdir()) / f"mira-atlas-roads-{os.getuid()}-{key}.json"
    if kept.exists() and kept.stat().st_uid == os.getuid():
        return json.loads(kept.read_text())
    by = collections.defaultdict(list)
    for j in jobs:
        by[j[3][0], j[3][1]].append(j)
    out = collections.defaultdict(lambda: collections.defaultdict(dict))
    with cf.ProcessPoolExecutor(8, initializer=_start, initargs=(part,)) as pool:
        for L in pool.map(_group, sorted(by.values(), key=len, reverse=True)):
            for key, ch, k, r in L:
                out[key][ch][k] = r
    out = {k: [[r[q] for q in sorted(r)] for _, r in sorted(v.items())] for k, v in out.items()}
    kept.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":"))); return out


if __name__ == "__main__":
    import time
    t0 = time.time(); r = build(json.load(open(sys.argv[1])), {"power": {"steps": [{"t": t} for t in sys.argv[3].split("|")]}}); json.dump(r, open(sys.argv[2], "w"), separators=(",", ":"), ensure_ascii=False); print({k: len(v) for k, v in r["power"].items()}, round(time.time() - t0, 1), "s")
