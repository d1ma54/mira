"""Pictures of the board for the same pages: a window on one face, the copper of the open nets in their colours, the parts of the page with their work in
words beside them, everything else pale. Coordinates of the copper are 0.01 mm (../../afe/nets.py), a picture is drawn in points of the screen."""
import collections
import heapq
import json
import math
import subprocess
import sys
from html import escape
from pathlib import Path

import lead
from draw import Sheet, short, width

AFE = Path(__file__).resolve().parents[1] / "afe"
ROLE, CODE = 13.5, 12


def load(pcb, out):
    """the copper of the board, read by pcbnew in its own process"""
    if not out.exists() or out.stat().st_mtime < pcb.stat().st_mtime:
        subprocess.run(["/usr/bin/python3", str(AFE / "nets.py"), "--copper", str(pcb), str(out)], check=True, capture_output=True)
    return json.loads(out.read_text())


def span(R):
    """C401 C402 C403 -> C401–C403"""
    n = [int(r.lstrip("ABCDEFGHIJKLMNOPQRSTUVWXYZ")) for r in R]; return f"{R[0]}–{R[-1]}" if len(R) > 2 and n == list(range(n[0], n[0] + len(n))) else ", ".join(R)


def code(q):
    """R118 -> R118 · 63,4 кОм; RN101 -> RN101 · 4 × 10 кОм; two parts -> their numbers"""
    v = Sheet.lib.part[q][1] if " " not in q else ""; return span(q.split()) if " " in q else f"{q} · 4 × {short(v[3:])}" if v[:3] == "4x " else f"{q} · {short(v)}"


def area(r):
    return abs(sum(r[j] * r[(j + 3) % len(r)] - r[(j + 2) % len(r)] * r[j + 1] for j in range(0, len(r), 2))) / 2


def badge(x, y, n):
    """the number of a step, the same on the schematic and on the board"""
    return f'<g class="num"><circle cx="{x:.1f}" cy="{y:.1f}" r="8.5"/><text x="{x:.1f}" y="{y + 4.2:.1f}" font-size="12" font-weight="700" text-anchor="middle">{n}</text></g>'


class Board:
    def __init__(self, c):
        self.c = c; self.last = len(c["layers"]) - 1; self.at = {p[0]: i for i, p in enumerate(c["parts"])}; self.pads = collections.defaultdict(list)
        for n, Q in c["pads"].items():
            for q in Q:
                self.pads[q[0]].append((n.replace("{slash}", "/"), q))
        for i, (r, b, *e) in enumerate(c["parts"]):                              # a chip whose legs are drawn with the body: only the body, the legs are the pads
            if r[0] in "UQ" and self.pads[i]:
                mx, my = (e[0] + e[2]) / 2, (e[1] + e[3]) / 2; w0, h0 = e[2] - e[0], e[3] - e[1]
                for _, p in self.pads[i]:
                    if p[4] > 1.3 * p[5] and e[0] < p[2] < e[2] and p[4] < (.4 if r[0] == "U" else .5) * w0 and abs(p[2] - mx) > (.25 if r[0] == "U" else .2) * w0:
                        e[0 if p[2] < mx else 2] = round(p[2] + p[4] * (.27 if p[2] < mx else -.27))
                    elif p[5] > 1.3 * p[4] and e[1] < p[3] < e[3] and p[5] < .4 * h0 and abs(p[3] - my) > .25 * h0:
                        e[1 if p[3] < my else 3] = round(p[3] + p[5] * (.27 if p[3] < my else -.27))
                if e != c["parts"][i][2:6]:
                    c["parts"][i][2:6] = e
        self.net = lambda n: n.replace("/", "{slash}") if n.replace("/", "{slash}") in c["tracks"] or n.replace("/", "{slash}") in c["pads"] else n

    def box(self, refs, face, pad=1.5):
        P = [self.c["parts"][self.at[r]] for r in refs if self.c["parts"][self.at[r]][1] == face]
        return [min(p[2] for p in P) / 100 - pad, min(p[3] for p in P) / 100 - pad, max(p[4] for p in P) / 100 + pad, max(p[5] for p in P) / 100 + pad]

    def track(self, a, b):
        """("U404.6", "U405.1") -> the net and the way along its copper from pad to pad, [(x mm, y mm), ...], every layer; a point (x, y) may stand for a pad"""
        def pads(q):
            i, n = self.at[q.rsplit(".", 1)[0]], q.rsplit(".", 1)[1]; return [(m, p) for m, p in self.pads[i] if str(p[1]) == n]
        A = pads(a) if isinstance(a, str) else [(a[0], [0, 0, a[1] * 100, a[2] * 100, 60, 60, 0, 0, -1])]; m = A[0][0]; net = self.net(m); B = pads(b) if isinstance(b, str) else None; b = b if B else b[1:]; S = 12; grid, near = {}, collections.defaultdict(list); pts = []

        def add(l, x, y):
            k = (l, round(x), round(y))
            if k not in grid:
                grid[k] = len(pts); pts.append((l, x, y)); near[l, int(x // S), int(y // S)].append(grid[k])
            return grid[k]
        E = collections.defaultdict(list)

        def tie(i, j, z):
            E[i].append((j, z)); E[j].append((i, z))
        for l, tw, *rest in self.c["tracks"].get(net, []):
            P = rest[-1]; old = None
            for i in range(0, len(P) - 2, 2):
                d = math.hypot(P[i + 2] - P[i], P[i + 3] - P[i + 1]); n = max(1, math.ceil(d / 6))
                for j in range(n + 1):
                    q = add(l, P[i] + (P[i + 2] - P[i]) * j / n, P[i + 1] + (P[i + 3] - P[i + 1]) * j / n)
                    if old is not None and old != q:
                        tie(old, q, math.dist(pts[old][1:], pts[q][1:]))
                    old = q
        for v in self.c["vias"].get(net, []):
            V = [add(l, v[0], v[1]) for l in range(len(self.c["layers"]))]
            for q in V[1:]:
                tie(V[0], q, 30)
        ends = lambda Q: {add(l, p[2], p[3]): p for _, p in Q for l in (range(len(self.c["layers"])) if p[8] < 0 else [p[8]])}
        start, goal = ends(A), ends(B) if B else {}
        for i, (l, x, y) in enumerate(pts):                                      # what touches
            for u in (-1, 0, 1):
                for v in (-1, 0, 1):
                    for j in near[l, int(x // S) + u, int(y // S) + v]:
                        if j < i and math.dist(pts[j][1:], (x, y)) < 9:
                            tie(i, j, math.dist(pts[j][1:], (x, y)) + .5)
        for Q in (start, goal):
            for i, p in Q.items():
                for j, (l, x, y) in enumerate(pts):
                    if l == pts[i][0] and j != i and abs(x - p[2]) < p[4] / 2 + 3 and abs(y - p[3]) < p[5] / 2 + 3:
                        tie(i, j, math.dist((x, y), (p[2], p[3])))
        if not B:
            j = min(range(len(pts)), key=lambda j: math.dist(pts[j][1:], (b[0] * 100, b[1] * 100))); assert math.dist(pts[j][1:], (b[0] * 100, b[1] * 100)) < 40, (a, b); goal = {j: None}
        D = {i: 0. for i in start}; P = {}; H = [(0., i) for i in start]
        while H:
            z, i = heapq.heappop(H)
            if i in goal:
                break
            if z > D[i]:
                continue
            for j, y in E[i]:
                if z + y < D.get(j, 1e9):
                    D[j] = z + y; P[j] = i; heapq.heappush(H, (z + y, j))
        else:
            raise AssertionError(f"no copper between {a} and {b}")
        W = [i]
        while W[-1] in P:
            W.append(P[W[-1]])
        W = [(pts[i][1] / 100, pts[i][2] / 100) for i in W[::-1]]; out = W[:1]
        for p, q in zip(W[1:], W[2:] + [None]):                                  # only the corners
            o = out[-1]
            if q is None or abs((p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])) > .02 * math.dist(o, q) + 1e-6:
                out.append(p)
        return m, out

    def joined(self, m, O, every, own, marks):
        """the copper of a net that touches the parts of the page (or a mark): without the stubs and vias of other parts. every: also the layers that are not seen.
        -> tracks [(layer, width, path)], vias [(x, y, d)], areas on this side"""
        c = self.c; T = [(l, tw, rest[-1]) for l, tw, *rest in c["tracks"].get(m, []) if l == O or every]; U = c["vias"].get(m, []); A = [(l, R) for l, *R in c["areas"].get(m, []) if l == O]
        P = [(p[2] - p[4] / 2 - 4, p[3] - p[5] / 2 - 4, p[2] + p[4] / 2 + 4, p[3] + p[5] / 2 + 4) for i in own for n, p in self.pads[i] if self.net(n) == m and (p[8] < 0 or p[8] == O or every)] + [(x * 100 - 60, y * 100 - 60, x * 100 + 60, y * 100 + 60) for x, y in marks]
        par = list(range(len(T) + len(U) + len(A) + 1)); home = len(par) - 1

        def root(i):
            while par[i] != i:
                par[i] = par[par[i]]; i = par[i]
            return i

        def off(x, y, p):
            """how far a point is from a path"""
            b = 1e9
            for i in range(0, len(p) - 2, 2):
                ax, ay, dx, dy = p[i], p[i + 1], p[i + 2] - p[i], p[i + 3] - p[i + 1]; t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy or 1))); b = min(b, math.hypot(x - ax - t * dx, y - ay - t * dy))
            return b
        tie = lambda i, j: par.__setitem__(root(i), root(j)); ends = [((p[0], p[1]), (p[-2], p[-1])) for *_, p in T]; bb = [(min(p[::2]), min(p[1::2]), max(p[::2]), max(p[1::2])) for *_, p in T]
        for i, (l, tw, p) in enumerate(T):
            for j, (l2, tw2, p2) in enumerate(T):
                g = max(tw, tw2) / 2 + 2
                if i != j and l == l2 and bb[i][0] - g < bb[j][2] and bb[i][2] + g > bb[j][0] and bb[i][1] - g < bb[j][3] and bb[i][3] + g > bb[j][1] and root(i) != root(j) and any(off(*e, p2) < g for e in ends[i]):
                    tie(i, j)
            for j, q in enumerate(U):
                g = tw / 2 + q[2] / 2
                if bb[i][0] - g < q[0] < bb[i][2] + g and bb[i][1] - g < q[1] < bb[i][3] + g and off(q[0], q[1], p) < g:
                    tie(i, len(T) + j)
            if any(b[0] < e[0] < b[2] and b[1] < e[1] < b[3] for b in P for e in ends[i]) or any(off((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, p) < tw / 2 + 12 for b in P):
                tie(i, home)
        for j, q in enumerate(U):
            if any(b[0] < q[0] < b[2] and b[1] < q[1] < b[3] for b in P):
                tie(len(T) + j, home)
        for k, (l, R) in enumerate(A):
            a = len(T) + len(U) + k; r = R[0]; x = [r[i:i + 2] for i in range(0, len(r), 2)]; within = lambda u, v: sum((a1[1] > v) != (b1[1] > v) and u < (b1[0] - a1[0]) * (v - a1[1]) / (b1[1] - a1[1]) + a1[0] for a1, b1 in zip(x, x[1:] + x[:1])) % 2
            for i, (l2, tw, p) in enumerate(T):
                if l2 == l and any(within(*e) for e in ends[i]):
                    tie(a, i)
            for j, q in enumerate(U):
                if within(q[0], q[1]):
                    tie(a, len(T) + j)
            if any(within((b[0] + b[2]) / 2, (b[1] + b[3]) / 2) or any(b[0] < u < b[2] and b[1] < v < b[3] for u, v in x) for b in P):
                tie(a, home)
        h = root(home); return [t for i, t in enumerate(T) if root(i) == h], [q for j, q in enumerate(U) if root(len(T) + j) == h], [q for k, q in enumerate(A) if root(len(T) + len(U) + k) == h]

    def picture(self, key, face, box, nets, say, num=None, w=744, h=494, names=(), left=(), right=(), marks=(), zones=0, through=(), notes=(), pins=(), flow=(), way=(), locate=1, legend=None, title="", quiet=0, dim=2, rows=0, top=30, brief=0, hide=(), more=(), bare=0, land=0):
        """box: mm of the board that must be seen; the rest of the picture is filled with what lies around it, paler.
        say: {part: its work}, drawn beside the board with a line to the part; num: {part: number of the step}, the same as on the schematic. A part of the other side is drawn dashed
        names: parts that are drawn without words; marks: [(x mm, y mm, words, net, side, number)]: where a wire comes from or goes to. notes: [(x mm, y mm, words, net)]: words on the board
        way: [(net, [(x mm, y mm), ...]), ...]: the way of the current as one thick line over the copper and through the parts, with arrows
        zones: 1 = also the areas of the inner layers, or the nets whose areas are shown on every layer. through: nets drawn on every layer, dashed where they run inside or on the other face
        flow: [(x mm, y mm, r l u d)]: arrows on the copper. quiet: nothing of the other parts. dim: nets that are shown paler, 1 = all signals, 2 = those that go on to other pages (more: parts of this page that stand on the other side). hide: [x0, y0, x1, y1]: no lines here
        bare: only the parts and the contacts, no lines. land: the big parts are shown pale with their names, to find the place on a real card
        rows: 1 = the words stand above and below the board instead of beside it, 2 = only above, 3 = only below. top: the biggest scale, points for a millimetre. brief: the number of a part without its value. legend: None = what the picture shows"""
        given = {k: v for k, v in locals().items() if k != "self"}; way = [q if isinstance(q[1], list) else self.track(*q) for q in way]
        c, O = self.c, self.last if face else 0; num = num or {}; out = []; role = lambda r: say[r].split("|"); dot = 22 if num else 0; talk = bool(say or marks); ghost = lambda q: all(c["parts"][self.at[r]][1] != face for r in q.split())
        tag = lambda q: (span(q.split()) if brief else code(q)) + (" · на обороте" if ghost(q) and not brief else "")
        room = max([width(z, ROLE) + dot for r in say for z in role(r)] + [width(tag(r), CODE, 400) + dot for r in say] + [width(z, 14) + 20 + dot for m in marks for z in m[2].split("|")], default=0) + 46 if talk else 0
        if rows:
            room = (max([17 * len(v.split("|")) + 15 for v in say.values()] + [18 * len(m[2].split("|")) + 10 for m in marks], default=0) + 34) if talk else 0
        W = w - (2 * room if not rows else 20); low = 46 if legend is None or legend else 42 if locate else 6; high = 24 if title else 0
        k = min(top, W / (box[2] - box[0]), (h - low - high - 12 - (room * (2 if rows == 1 else 1) if rows else 0)) / (box[3] - box[1])); cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2 + (low - high - (room if rows == 2 else -room if rows == 3 else 0)) / 2 / k
        if talk and not rows:                                                    # no side edge of the card behind the words
            half = (box[2] - box[0]) * k / 2; clear = lambda d: all(not w - room + 14 < w / 2 + (e - cx) * k + d < w - 16 and not 16 < w / 2 + (e - cx) * k + d < room - 14 for e in (0, c["w"] / 100))
            if not title:                                                        # the card begins near the upper edge of the picture, or ends near the lower one
                u, v = h / 2 - cy * k, h / 2 + (c["h"] / 100 - cy) * k; cy += (u - 30) / k if u > 30 and v > h - low - 12 else 0
                v = h / 2 + (c["h"] / 100 - cy) * k; u = h / 2 - cy * k; cy -= min((h - low - 12 - v) / k, max(0, (4 - u) / k)) if v < h - low - 12 else 0
            d = next((d for q in range(0, 90, 3) for d in (q, -q) if clear(d) and (q == 0 or w / 2 - half + d > room - 8 and w / 2 + half + d < w - room + 8)), 0); cx -= d / k
        X = lambda v: round(w / 2 + (v / 100 - cx) * k, 1); Y = lambda v: round(h / 2 + (v / 100 - cy) * k, 1); S = lambda v: round(v / 100 * k, 1); view = [(cx - w / 2 / k) * 100, (cy - h / 2 / k) * 100, (cx + w / 2 / k) * 100, (cy + h / 2 / k) * 100]
        pt = lambda mx, my: (round(w / 2 + (mx - cx) * k, 1), round(h / 2 + (my - cy) * k, 1))
        sees = lambda b: b[0] < view[2] and b[2] > view[0] and b[1] < view[3] and b[3] > view[1]; path = lambda p, z=0: "M" + "L".join(f"{X(p[i])} {Y(p[i + 1])}" for i in range(0, len(p), 2)) + ("z" if z else ""); free = [room, high, w - room, h - low] if not rows else [0, high + (room if rows != 3 else 0), w, h - low - (room if rows != 2 else 0)]
        inside = lambda q: not talk or (X(q[0]) > free[0] and X(q[2]) < free[2] and Y(q[1]) > (4 if not rows else free[1]) and Y(q[3]) < free[3] + 6); own = {self.at[r] for q in (*say, *names) for r in q.split()}; pale, pp, used = [], [], set(); big = []; copper = []
        out.append(f'<path class="pcb" d="{"".join(path(e, 1) for e in c["edge"])}"/>')
        for i, (r, b, *q) in enumerate(c["parts"]):                              # what else stands here, pale, but never under the words
            if i in own or not sees(q) or b != face or quiet and r != "J101" or (not inside(q) and r != "J101"):
                continue
            if land and r != "J101" and (q[2] - q[0]) * (q[3] - q[1]) < 12e4:
                continue
            here = [p for _, p in self.pads[i] if (p[8] < 0 or p[8] == O) and sees([p[2] - 1, p[3] - 1, p[2] + 1, p[3] + 1]) and (r != "J101" or not talk or X(p[2]) > free[0] and X(p[2]) < free[2] and Y(p[3]) < free[3])]
            if r != "J101":
                pale.append(f"M{X(q[0])} {Y(q[1])}H{X(q[2])}V{Y(q[3])}H{X(q[0])}z"); used.add("pale")
                if land and S(q[2] - q[0]) > width(r, 10) + 4:
                    copper.append(([(X((q[0] + q[2]) / 2) + v * width(r, 10) / 2, Y((q[1] + q[3]) / 2)) for v in (-1, 1)], 40)); big.append(f'<text class="land" x="{X((q[0] + q[2]) / 2)}" y="{Y((q[1] + q[3]) / 2)}" font-size="10.5" font-weight="600" text-anchor="middle" dominant-baseline="central">{r}</text>')
            pp += [self.pad(p, X, Y, S) for p in here]
        out.append(f'<path class="away" d="{"".join(pale)}"/><path class="apad" d="{"".join(pp)}"/>{"".join(big)}')
        clip = f' clip-path="url(#c_{key})"' if talk else ""                     # no copper under the words: it fades away before them
        if talk:
            out.append(f'<clipPath id="c_{key}"><rect x="{free[0] - 12:.0f}" y="{free[1] - 12 if rows else 0:.0f}" width="{free[2] - free[0] + 24:.0f}" height="{free[3] - free[1] + 24 if rows else h - low + 2:.0f}"/></clipPath>')
            a, b, d = free[0] - 12, free[2] + 12, 26 / (free[2] - free[0] + 24)
            if not rows:
                out.append(f'<linearGradient id="g_{key}"><stop offset="0" stop-color="#000"/><stop offset="{d:.3f}" stop-color="#fff"/><stop offset="{1 - d:.3f}" stop-color="#fff"/><stop offset="1" stop-color="#000"/></linearGradient><mask id="m_{key}" maskUnits="userSpaceOnUse" x="{a:.0f}" y="-400" width="{b - a:.0f}" height="{h + 800}"><rect x="{a:.0f}" y="-400" width="{b - a:.0f}" height="{h + 800}" fill="url(#g_{key})"/></mask>')
        under = len(out); out.append("")
        away = lambda n: any(r not in here for r, _ in Sheet.nets_of.get(n, [])); here = {c["parts"][i][0] for i in own} | {*more}
        dim = [n for n in nets if Sheet.tone(n) == "sig" and (dim == 1 or away(n))] if dim in (1, 2) else dim       # a signal that goes on to another page is paler
        for n in sorted(nets, key=lambda n: n in dim, reverse=True):
            m = self.net(n); t = Sheet.tone(n); g = []; tr = collections.defaultdict(list); hit = ""; plane = any(0 < q[0] < self.last for q in c["areas"].get(m, [])); every = n in through or not plane and not zones == 1
            tracks, vias, areas = self.joined(m, O, every, own, [(q[0], q[1]) for q in marks if q[3] == n]); field = zones and (zones == 1 or n in zones)
            if bare:
                tracks, vias, areas = [], [], []
            if field:                                                            # where the supply runs inside the board
                for l, *R in c["areas"].get(m, []):
                    if 0 < l < self.last:
                        g.append(f'<path class="zone in" d="{"".join(path(r, 1) for i, r in enumerate(R) if i == 0 or area(r) > 6e4)}"/>'); used.add("field:" + t)
            used |= {"sw"} if areas and t == "sw" else set()
            for l, R in areas:
                g.append(f'<path class="zone" d="{"".join(path(r, 1) for r in R)}"/>')
            for l, tw, p in tracks:
                if sees([min(p[::2]), min(p[1::2]), max(p[::2]), max(p[1::2])]) and not any(b[0] * 100 < u < b[2] * 100 and b[1] * 100 < v < b[3] * 100 for b in hide for u, v in zip(p[::2], p[1::2])):
                    tr[l == O, tw].append(path(p)); hit += path(p); used |= {"in"} if l != O else {"sig"} if t == "sig" else {"sw"} if t == "sw" else set(); copper.append(([(X(u), Y(v)) for u, v in zip(p[::2], p[1::2])], 2 if n in dim or l != O else 4))
            for (front, tw), P in sorted(tr.items()):
                g.append(f'<path class="tr{"" if front else " in"}" stroke-width="{max(S(tw), 2.2) if front else max(min(S(tw), 5), 2.2)}" d="{"".join(P)}"/>')
            v = [(X(q[0]), Y(q[1]), max(S(q[2]) / 2, 2.2)) for q in vias if sees([q[0], q[1], q[0], q[1]])]; used |= {"via"} if v else set()
            out.append(f'<g class="net t-{t}{" dim" if n in dim else ""}" data-n="{escape(n)}"{clip}><path class="hit" d="{hit}"/>{"".join(g)}<g class="via">' + "".join(f'<circle cx="{x}" cy="{y}" r="{r:.1f}"/><circle class="bore" cx="{x}" cy="{y}" r="{r * .42:.1f}"/>' for x, y, r in v) + "</g></g>")
        if talk and not rows:
            out.insert(under + 1, f'<g mask="url(#m_{key})">'); out.append("</g>")
        lit = set(nets); spot, signs = {}, []; slot = self.at.get("J101"); over = []
        if slot is not None and slot not in own:                                 # the contacts of the slot that carry the open nets
            g = "".join(f'<path class="pad t-{Sheet.tone(n)}" d="{self.pad(p, X, Y, S)}"/>' for n, p in self.pads[slot] if n in lit and (p[8] < 0 or p[8] == O) and sees([p[2] - 1, p[3] - 1, p[2] + 1, p[3] + 1]) and (not talk or free[0] - 14 < X(p[2]) < free[2] + 14))
            out.append(f'<g class="part" data-r="J101"{clip}>{g}</g>' if g else "")
        for i in sorted(own, key=lambda i: -(c["parts"][i][4] - c["parts"][i][2]) * (c["parts"][i][5] - c["parts"][i][3])):
            r, b, *q = c["parts"][i]; back = b != face and r != "J101"; L = O if r == "J101" else self.last if b else 0; x0, y0, x1, y1 = X(q[0]), Y(q[1]), X(q[2]), Y(q[3]); pad = ""; P = [(n, p) for n, p in self.pads[i] if p[8] < 0 or p[8] == L]; spot[r] = [min([x0] + [X(p[2] - p[4] / 2) for _, p in P]), min([y0] + [Y(p[3] - p[5] / 2) for _, p in P]), max([x1] + [X(p[2] + p[4] / 2) for _, p in P]), max([y1] + [Y(p[3] + p[5] / 2) for _, p in P])]
            for n, p in P:
                pad += f'<path class="pad {"t-" + Sheet.tone(n) if n in lit else "minus" if n == "GND" else "off"}" d="{self.pad(p, X, Y, S)}"/>'; used |= {"gnd"} if n == "GND" else set()
            # its number where it stands on no pad: between the pads, level if it can; on a small part over its pads
            fx0, fx1, fy0, fy1 = x0, x1, y0, y1; name = ""; used |= {"ghost"} if back else set()
            for _, p in P:
                a = [X(p[2] - p[4] / 2), Y(p[3] - p[5] / 2), X(p[2] + p[4] / 2), Y(p[3] + p[5] / 2)]; mx, my = (x0 + x1) / 2, (y0 + y1) / 2
                if a[0] < mx < a[2] and a[1] < my < a[3]:                        # a pad under the whole chip
                    continue
                if abs((a[0] + a[2]) / 2 - mx) / (x1 - x0) > abs((a[1] + a[3]) / 2 - my) / (y1 - y0):
                    fx0, fx1 = (max(fx0, a[2]), fx1) if a[2] < mx else (fx0, min(fx1, a[0]))
                else:
                    fy0, fy1 = (max(fy0, a[3]), fy1) if a[3] < my else (fy0, min(fy1, a[1]))
            flat = spot[r][2] - spot[r][0] > spot[r][3] - spot[r][1]
            for B, most, up in (((fx0, fy0, fx1, fy1), 13.5, 0), *[(spot[r], 11.5, 0)] * flat, ((fx0, fy0, fx1, fy1), 13.5, 1), (spot[r], 11.5, int(not flat))):
                a, z = (B[2] - B[0], B[3] - B[1]) if not up else (B[3] - B[1], B[2] - B[0]); s = min(most, z * .8, (a - 3) / width(r, 1))
                if s >= 9 and r[:2] != "TP" and r != "J101":
                    mx, my = (B[0] + B[2]) / 2, (B[1] + B[3]) / 2; spin = f' transform="rotate(-90 {mx:.1f} {my:.1f})"' if up else ""; name = f'<text class="on" x="{mx:.1f}" y="{my:.1f}" font-size="{s:.1f}" font-weight="600" text-anchor="middle" dominant-baseline="central"{spin}>{r}</text>'; t = width(r, s) / 2; signs.append((mx - (s / 2 if up else t), my - (t if up else s / 2), mx + (s / 2 if up else t), my + (t if up else s / 2))); break
            band = ""
            if r[0] == "D" and len(P) == 2:                                      # the stripe of a diode: this end is its minus
                K = [p for (n, p), (_, q) in zip(P, P) if str(p[1]) == next((q["num"] for _, ps in Sheet.lib.sym[Sheet.lib.part[r][0]].values() for q in ps if q["name"] == "K"), "")]
                if K:
                    a = X(K[0][2]), Y(K[0][3]); band = (f'<path class="band" d="M{fx1 - 5 if a[0] > (x0 + x1) / 2 else fx0 + 5:.1f} {y0}V{y1}"/>' if x1 - x0 > y1 - y0 else f'<path class="band" d="M{x0} {fy1 - 5 if a[1] > (y0 + y1) / 2 else fy0 + 5:.1f}H{x1}"/>')
            tags = ""
            if r in pins:                                                        # the names of the pins outside the body
                by = {}
                for _, ps in Sheet.lib.sym[Sheet.lib.part[r][0]].values():
                    for q in ps:
                        by.setdefault(q["num"], q["name"].replace("~{", "").replace("}", ""))
                for _, p in P:
                    px, py = X(p[2]), Y(p[3]); z = by.get(str(p[1]), ""); flat = abs(px - (x0 + x1) / 2) / (x1 - x0) > abs(py - (y0 + y1) / 2) / (y1 - y0)
                    if z:
                        tags += f'<text class="pin" x="{X(p[2] + p[4] / 2) + 5 if px > (x0 + x1) / 2 else X(p[2] - p[4] / 2) - 5:.1f}" y="{py + 4:.1f}" font-size="11" text-anchor="{"start" if px > (x0 + x1) / 2 else "end"}">{escape(z)}</text>' if flat else f'<text class="pin" x="{px}" y="{Y(p[3] + p[5] / 2) + 12 if py > (y0 + y1) / 2 else Y(p[3] - p[5] / 2) - 5:.1f}" font-size="11" text-anchor="middle">{escape(z)}</text>'
            rim = "" if r[:2] == "TP" else f'<rect class="rim" x="{x0}" y="{y0}" width="{x1 - x0:.1f}" height="{y1 - y0:.1f}" rx="2"/>'
            if not back and rim:
                out[under] += f'<g class="part" data-r="{r}"><rect class="case" x="{x0}" y="{y0}" width="{x1 - x0:.1f}" height="{y1 - y0:.1f}" rx="2"/></g>'
            (over if max(x1 - x0, y1 - y0) < 14 else out).append(f'<g class="part{" ghost" if back else ""}" data-r="{r}"><rect class="hit" x="{x0 - 3}" y="{y0 - 3}" width="{x1 - x0 + 6:.1f}" height="{y1 - y0 + 6:.1f}"/>{rim}{band}{pad}</g>')
            if r[:2] == "TP" and r not in " ".join(say).split() and not any(x0 - 4 < u < x1 + 4 and y0 - 4 < v < y1 + 4 for u, v in (pt(*m[:2]) for m in marks)):
                name, a = self.beside(spot[r], r, [(pt(*a), pt(*b)) for _, P in way for a, b in zip(P, P[1:])], free if talk else [0, 0, w, h]); copper.append((a, 60))    # a place for the probe: a round pad with its number beside it
            if name or tags:
                over.append(f'<g class="part over" data-r="{r}">{name}{tags}</g>')
        for ax, ay, d in flow:
            out.append(arrow(*pt(ax, ay), *{"r": (1, 0), "l": (-1, 0), "d": (0, 1), "u": (0, -1)}[d]))
        ways = [(n, [pt(*q) for q in P]) for n, P in way]                         # the way of the current: one thick line from the first part to the last
        if ways:
            used.add("way"); out.append("".join(f'<path class="wayb" d="{lead.curve(P, 9)}"/>' for _, P in ways) + "".join(f'<path class="way t-{Sheet.tone(n)}" d="{lead.curve(P, 9)}"/>' for n, P in ways)); copper += [(P, 14) for _, P in ways]
            for n, P in ways:
                D = [(math.dist(a, b), a, b) for a, b in zip(P, P[1:])]; far = [q for q in D if q[0] > 44] or [max(D)]
                for l, a, b in far:
                    u, v = (b[0] - a[0]) / l, (b[1] - a[1]) / l; m = max(1, int(l // 110))
                    for i in range(m):                                           # in the middle of its piece, but on no number
                        at = [(a[0] + u * l * f, a[1] + v * l * f) for f in ((i + .5 + d) / m for d in (0, .12, -.12, .2, -.2, .28, -.28, .34, -.34))]; free_at = [q for q in at if not any(z[0] - 8 < q[0] < z[2] + 8 and z[1] - 8 < q[1] < z[3] + 8 for z in signs)]
                        out.append(arrow(*(free_at or at)[0], u, v) if free_at or len(far) == 1 else "")
        frames, L, nails, late = {}, [], {}, []
        for q, words in say.items():
            b = [min(spot[r][0] for r in q.split()), min(spot[r][1] for r in q.split()), max(spot[r][2] for r in q.split()), max(spot[r][3] for r in q.split())]
            if " " in q:                                                         # they stand together: one frame around them
                b = [b[0] - 5, b[1] - 5, b[2] + 5, b[3] + 5]; out.append(f'<rect class="pair" x="{b[0]:.1f}" y="{b[1]:.1f}" width="{b[2] - b[0]:.1f}" height="{b[3] - b[1]:.1f}" rx="6"/>'); frames[q] = b
            n = num.get(q.split()[0]); L.append((q, words.split("|"), b, None, n))
            if n:
                e = c["parts"][self.at[q]][2:6] if " " not in q else None; e = e and [X(e[0]), Y(e[1]), X(e[2]), Y(e[3])]; b = e if e and b[0] < e[0] - 2 and b[1] < e[1] - 2 and b[2] > e[2] + 2 and b[3] > e[3] + 2 else b      # pads on all four sides: the corner of the body
                at = self.corner(b, [v for r, v in spot.items() if r not in q.split()], ways); nails[f"#{n}{q}"] = [at[0] - 9, at[1] - 9, at[0] + 9, at[1] + 9]; late.append(badge(*at, n))
        L += [(f"@{i}", m[2].split("|"), [*pt(m[0], m[1]), *pt(m[0], m[1])], m[3], m[5] if len(m) > 5 else None) for i, m in enumerate(marks)]; fixed = {**{r: 0 for r in left}, **{r: 1 for r in right}, **{f"@{i}": int(m[4] == "r") for i, m in enumerate(marks) if m[4]}}
        if rows > 1:
            fixed = {q[0]: int(rows == 3) for q in L}
        if L:
            C = self.callouts(L, w, h, free, {**{r: v for r, v in spot.items() if r != "J101"}, **nails}, frames, copper, fixed, rows, tag, [(X(e[i]), Y(e[i + 1]), X(e[i + 2]), Y(e[i + 3])) for e in c["edge"] for i in range(0, len(e) - 2, 2)])
            if C is None:
                assert h < 900 and w < 1100, (key, "the words do not fit")
                return self.picture(**{**given, "h": h + 24} if not rows else {**given, "w": w + 30, "h": h + 20})
            out += C
        out += [*over, *late]
        for mx, my, words, n in notes:
            x, y = pt(mx, my); out.append(f'<g class="field t-{Sheet.tone(n) if n else "sig"}">' + "".join(f'<text x="{x}" y="{y + 16 * i:.1f}" font-size="13" font-weight="600">{escape(z)}</text>' for i, z in enumerate(words.split("|"))) + "</g>")
        if low > 6:
            out.append(f'<rect class="strip" x="-400" y="{h - low + 2}" width="{w + 800}" height="{low + 200}"/>')
        if locate:
            f = 96 / c["w"]; lw, lh = 96, c["h"] * f; lx, ly = w - lw - 14, h - lh - 9; a, b = max(0, view[0]), max(0, view[1]); d, e = min(c["w"], view[2]), min(c["h"], view[3])
            out.append(f'<g class="loc"><rect class="lb" x="{lx}" y="{ly:.1f}" width="{lw}" height="{lh:.1f}" rx="2"/><rect class="lv" x="{lx + a * f:.1f}" y="{ly + b * f:.1f}" width="{(d - a) * f:.1f}" height="{(e - b) * f:.1f}"/><text x="{lx - 10}" y="{h - 26}" font-size="12" text-anchor="end">{"обратная сторона," if face else "лицевая сторона,"}</text><text x="{lx - 10}" y="{h - 11}" font-size="12" text-anchor="end">{"вид сквозь плату" if face else "место в рамке"}</text></g>')
        if title:
            out.append(f'<text class="side" x="14" y="17" font-size="13.5" font-weight="600">{escape(title)}</text>')
        x, y, end = 14, h - 31, w - (250 if locate else 14); free_ = {"v24": "24 В", "aon": "3,3 В", "v5": "5 В", "v3": "3,3 В", "p18": "18 В", "n18": "−18 В"}
        for q in ("way", *(f"field:{t}" for t in free_), "sw", "gnd", "in", "via", "ghost", "pale"):
            if q in used and (legend is None or q.split(":")[0] in legend):
                words = free_[q[6:]] + " внутри платы" if q[:5] == "field" else {"way": "путь тока" if any(Sheet.tone(n) != "sig" for n, _ in way) else "путь сигнала", "sw": "толчки", "in": "дорожка внутри платы", "via": "переход на другой слой", "gnd": "земля", "ghost": "деталь на обороте", "pale": "детали с других страниц"}[q]; d = {"way": 32, "sw": 27, "in": 28, "via": 16, "gnd": 17, "ghost": 24, "pale": 24}.get(q, 25)
                if x + d + width(words, 12, 400) > end:
                    x, y = 14, y + 20
                    if y > h:
                        break
                sign = {"way": f'<path class="wayl" d="M{x} {y}h24"/>{arrow(x + 12, y, 1, 0, 7)}', "sw": f'<path class="ls1 t-sw" d="M{x} {y}h20"/>', "in": f'<path class="li1" d="M{x} {y}h22"/>', "via": f'<circle class="lv1" cx="{x + 5}" cy="{y}" r="5"/><circle class="bore" cx="{x + 5}" cy="{y}" r="2"/>', "gnd": f'<rect class="lg1" x="{x}" y="{y - 5}" width="11" height="10"/>',
                        "ghost": f'<rect class="rim lgh" x="{x}" y="{y - 5}" width="18" height="10" rx="2"/>', "pale": f'<path class="apad" d="M{x} {y - 5}h5v10h-5zM{x + 13} {y - 5}h5v10h-5z"/><path class="away" d="M{x} {y - 5}h18v10h-18z"/>'}.get(q) or f'<g class="t-{q[6:]}"><rect class="zone in lf1" x="{x}" y="{y - 6}" width="18" height="12"/></g>'
                out.append(f'<g class="leg">{sign}<text x="{x + d}" y="{y + 4}" font-size="12">{words}</text></g>'); x += d + width(words, 12, 400) + 18
        return f'<svg class="brd" style="flex-grow:{h}" viewBox="0 0 {w} {h}" role="img">{"".join(out)}</svg>'

    @staticmethod
    def beside(b, r, lines, free):
        """the number of a probe point where no line runs: below, above, right or left of it"""
        mx, my = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2; t = width(r, 10.5); C = [(mx, b[3] + 11, "middle", mx, b[3] + 7), (mx, b[1] - 4, "middle", mx, b[1] - 8), (b[2] + 4, my + 4, "start", b[2] + 4 + t / 2, my), (b[0] - 4, my + 4, "end", b[0] - 4 - t / 2, my)]
        x, y, a, u, v = min(C, key=lambda q: 50 * (q[3] - t / 2 < free[0] - 8 or q[3] + t / 2 > free[2] + 8) + sum(max(0, 12 - min(seg(q[3] + d, q[4], *l) for d in (-t / 3, 0, t / 3))) for l in lines) + C.index(q)); return f'<text class="on tp" x="{x:.1f}" y="{y:.1f}" font-size="10.5" font-weight="600" text-anchor="{a}">{r}</text>', [(u - t / 2, v), (u + t / 2, v)]

    @staticmethod
    def corner(b, others, ways):
        """where the number of a step stands at a part: the corner that is the emptiest"""
        def cost(x, y):
            return sum(max(0, 12 - max(o[0] - x, x - o[2], o[1] - y, y - o[3])) for o in others) + sum(max(0, 13 - seg(x, y, p, q)) for _, P in ways for p, q in zip(P, P[1:]))
        C = [(b[0], b[1]), (b[2], b[1]), (b[0], b[3]), (b[2], b[3])]; return min(C, key=lambda q: cost(*q) + .1 * C.index(q))

    @staticmethod
    def pad(p, X, Y, S):
        x, y, w, h, a, r = X(p[2]), Y(p[3]), S(p[4]), S(p[5]), p[6], p[7]
        if r and abs(w - h) < .2:
            return f"M{x - w / 2:.1f} {y}a{w / 2:.1f} {w / 2:.1f} 0 1 0 {w:.1f} 0a{w / 2:.1f} {w / 2:.1f} 0 1 0 {-w:.1f} 0"
        if a:
            t = -math.radians(a); C, s = math.cos(t), math.sin(t); return "M" + "L".join(f"{x + (u * C - v * s) / 2:.1f} {y + (u * s + v * C) / 2:.1f}" for u, v in ((-w, -h), (w, -h), (w, h), (-w, h))) + "z"
        return f"M{x - w / 2:.1f} {y - h / 2:.1f}h{w:.1f}v{h:.1f}h{-w:.1f}z"

    def callouts(self, L, w, h, free, solid, frames, copper, fixed, rows, tag, rim):
        """the words beside the parts and their lines, see lead.py"""
        H = {q[0]: 18 * len(q[1]) + 22 if q[3] else 17 * len(q[1]) + 27 for q in L}; flip = lambda r: (r[1], r[0], r[3], r[2]); way = lambda P: P
        if rows:                                                                 # the same with the axes changed: a row of words above and one below
            H = {q[0]: max(width(z, 14 if q[3] else ROLE) for z in q[1]) + 24 + (30 if q[4] else 0) if q[3] else max([width(z, ROLE) for z in q[1]] + [width(tag(q[0]), CODE, 400)]) + 10 + (22 if q[4] else 0) for q in L}; way = lambda P: [(y, x) for x, y in P]
            A, z = lead.place([(q[0], H[q[0]], flip(q[2]), bool(q[3])) for q in L], h, w, {k: flip(v) for k, v in solid.items()}, {k: flip(v) for k, v in frames.items()}, [(way(P), z) for P, z in copper], free[1] - 8, free[3] + 8, 4, w - 4, fixed, order=400 if rows > 1 else 40)
        else:
            wide = {q[0]: max(width(z, 14 if q[3] else ROLE) for z in q[1]) + (20 if q[3] else 0) for q in L}

            def bad(k, s, y):                                                    # the edge of the card would run through the words
                x0, x1 = (free[2] + 22, free[2] + 22 + wide[k]) if s else (free[0] - 22 - wide[k], free[0] - 22)
                return 25 * any(abs(a[1] - a[3]) < 8 and min(a[0], a[2]) < x1 and max(a[0], a[2]) > x0 and y + 1 < (a[1] + a[3]) / 2 < y + H[k] - 3 for a in rim)
            A, z = lead.place([(q[0], H[q[0]], q[2], bool(q[3])) for q in L], w, h, solid, frames, copper, free[0] - 14, free[2] + 14, 6 if not free[1] else free[1], free[3] + 4, fixed, bad=bad)
        if z > 1e8:
            return None
        out, late = [], []
        for r, t, b, net, nr in L:
            s, y, P = A[r]; up = s == 0; d = lead.curve(way(P))
            if net:
                tw = max(width(z, 14) for z in t) + 20; th = 18 * len(t) + 10
                x0, y0 = ((free[0] - 22 - tw if up else free[2] + 22), y + 6) if not rows else (y + (H[r] - tw) / 2 + (14 if nr else 0), free[1] - 16 - th if up else free[3] + 16); q = way(P)[0]; e = (x0 + tw if up else x0, q[1]) if not rows else (q[0], y0 + th if up else y0); tip = way(P)[-1]
                late.append(f'<g class="port t-{Sheet.tone(net)}" data-n="{escape(net)}"><path class="tieb" d="M{e[0]:.1f} {e[1]:.1f}L{d[1:]}"/><path class="tie" d="M{e[0]:.1f} {e[1]:.1f}L{d[1:]}"/><circle class="tip" cx="{tip[0]:.1f}" cy="{tip[1]:.1f}" r="4"/><rect class="tag" x="{x0:.1f}" y="{y0:.1f}" width="{tw:.1f}" height="{th}" rx="5"/>' + "".join(f'<text x="{x0 + tw / 2:.1f}" y="{y0 + 19 + 18 * i:.1f}" font-size="14" font-weight="600" text-anchor="middle">{escape(z)}</text>' for i, z in enumerate(t)) + (badge(x0 - 14 if up or rows else x0 + tw + 14, y0 + th / 2, nr) if nr else "") + "</g>"); continue
            first = width(t[0], ROLE)
            if rows:
                mx = y + H[r] / 2 + (11 if nr else 0); top = free[1] - 16 - 17 * len(t) - 3 if up else free[3] + 27; words = (badge(mx - first / 2 - 14, top - 4.5, nr) if nr else "") + "".join(f'<text class="role" x="{mx:.1f}" y="{top + 17 * j:.1f}" font-size="{ROLE}" font-weight="600" text-anchor="middle">{escape(z)}</text>' for j, z in enumerate(t)) + f'<text class="code" x="{mx:.1f}" y="{top + 17 * len(t):.1f}" font-size="{CODE}" text-anchor="middle">{escape(tag(r))}</text>'
            else:
                x = free[0] - 22 if up else free[2] + 22; a = "end" if up else "start"; words = (badge(x - first - 14 if up else x + first + 14, y + 10.5, nr) if nr else "") + "".join(f'<text class="role" x="{x:.1f}" y="{y + 15 + 17 * j:.1f}" font-size="{ROLE}" font-weight="600" text-anchor="{a}">{escape(z)}</text>' for j, z in enumerate(t)) + f'<text class="code" x="{x:.1f}" y="{y + 15 + 17 * len(t):.1f}" font-size="{CODE}" text-anchor="{a}">{escape(tag(r))}</text>'
            out.append(f'<g class="call" data-r="{r}"><path class="leadb" d="{d}"/><path class="lead" d="{d}"/>{words}</g>')
        return out + late


def seg(x, y, a, b):
    """how far a point is from a straight line"""
    dx, dy = b[0] - a[0], b[1] - a[1]; t = max(0, min(1, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy or 1))); return math.hypot(x - a[0] - t * dx, y - a[1] - t * dy)


def arrow(x, y, u, v, s=9):
    """the head of an arrow that looks along (u, v)"""
    return f'<path class="flow" d="M{x - s * .6 * u - s * .8 * v:.1f} {y - s * .6 * v + s * .8 * u:.1f}L{x + s * .9 * u:.1f} {y + s * .9 * v:.1f}L{x - s * .6 * u + s * .8 * v:.1f} {y - s * .6 * v - s * .8 * u:.1f}z"/>'
