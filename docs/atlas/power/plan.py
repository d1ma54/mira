"""The board of a page as a plain map: only the parts of the drawing, the way between them along the real copper, and the words right beside the parts.
Everything else of the card is a shadow. The words look for their places themselves: near their part, on no other part, on no line (settle)."""
import collections
import heapq
import math
import os
import sys
from html import escape

import numpy as np

import lead
from draw import Sheet, width
from face import area, CODE, ROLE, arrow, badge, code, span

SMALL = 7                                                                       # what a picture 6 % smaller costs, for every word on it
FINGERS = 35.3                                                                  # mm from the upper edge: here the contacts of the slot begin
CELL = 4                                                                        # the grid of the free places, points of the screen
DOT = 12                                                                        # a part on the picture of the whole card is never drawn smaller
HUES = (("v24", "24 В"), ("sw", "толчки"), ("aon", "3,3 В, есть всегда"), ("v5", "5 В"), ("v3", "3,3 В"), ("p18", "18 В"), ("n18", "−18 В"), ("sig", "сигнал"), ("gnd", "земля"))


class Field:
    """what it costs to lay words somewhere: a grid with its sums, so a rectangle of any size is four look-ups"""

    def __init__(self, w, h):
        self.nx, self.ny = int(w // CELL) + 2, int(h // CELL) + 2; self.c = np.zeros((self.ny, self.nx))

    def rect(self, x0, y0, x1, y1, z):
        a, b, c, d = max(0, int(x0 // CELL)), max(0, int(y0 // CELL)), min(self.nx, int(x1 // CELL) + 1), min(self.ny, int(y1 // CELL) + 1)
        if a < c and b < d:
            np.maximum(self.c[b:d, a:c], z, out=self.c[b:d, a:c])

    def line(self, P, r, z):
        for (ax, ay), (bx, by) in zip(P, P[1:]):
            n = max(1, int(math.hypot(bx - ax, by - ay) / CELL))
            for i in range(n + 1):
                x, y = ax + (bx - ax) * i / n, ay + (by - ay) * i / n; self.rect(x - r, y - r, x + r, y + r, z)

    def close(self):
        self.s = np.zeros((self.ny + 1, self.nx + 1)); self.s[1:, 1:] = self.c.cumsum(0).cumsum(1)

    def sums(self, x, y, w, h):
        """arrays of corners -> what lies under the rectangles"""
        a, b = (x // CELL).astype(int), (y // CELL).astype(int); c, d = np.minimum(self.nx, ((x + w) // CELL).astype(int) + 1), np.minimum(self.ny, ((y + h) // CELL).astype(int) + 1); s = self.s; return s[d, c] - s[b, c] - s[d, a] + s[b, a]

    def under(self, a, b):
        """what a thin line runs over"""
        n = max(1, int(math.dist(a, b) / 5)); t = 0.
        for i in range(1, n):
            x, y = int((a[0] + (b[0] - a[0]) * i / n) // CELL), int((a[1] + (b[1] - a[1]) * i / n) // CELL)
            t += self.c[y][x] if 0 <= y < self.ny and 0 <= x < self.nx else 0
        return t


def leader(R, boxes):
    """the line from the words to their part: as short as it can be, level or upright if it can"""
    if boxes[0][0] == boxes[0][2] and boxes[0][1] == boxes[0][3]:                 # a signal has a point, not a part: the same line as it will be drawn
        return min(((math.dist(*lead2(R, b)), *lead2(R, b)) for b in boxes), key=lambda q: q[0])
    best = None
    for b in boxes:
        x0, x1 = max(R[0], b[0]), min(R[2], b[2]); y0, y1 = max(R[1], b[1]), min(R[3], b[3])
        if x0 < x1 - 2:                                                          # one above the other
            x = (x0 + x1) / 2; x = min(max((b[0] + b[2]) / 2, x0 + 1), x1 - 1); a, e = ((x, R[3]), (x, b[1])) if R[3] <= b[1] + 1 else ((x, R[1]), (x, b[3]))
        elif y0 < y1 - 2:
            y = min(max((R[1] + R[3]) / 2, y0 + 1), y1 - 1); a, e = ((R[2], y), (b[0], y)) if R[2] <= b[0] + 1 else ((R[0], y), (b[2], y))
        else:
            e = (b[0] if R[2] <= b[0] + 2 else b[2], min(max((R[1] + R[3]) / 2, b[1] + 2), b[3] - 2) if b[3] - b[1] > 6 else (b[1] + b[3]) / 2); a = (R[2] if R[2] <= b[0] + 2 else R[0], (R[1] + R[3]) / 2)
        d = math.dist(a, e)
        if best is None or d < best[0]:
            best = d, a, e
    return best


def crossing(p, q, r, s):
    """arrays of lines p-q (n, 2) and r-s (m, 2) -> which of them cross, (n, m)"""
    p, q, r, s = p[:, None], q[:, None], r[None], s[None]; d = lambda a, b, c: (b[..., 0] - a[..., 0]) * (c[..., 1] - a[..., 1]) - (b[..., 1] - a[..., 1]) * (c[..., 0] - a[..., 0])
    return (d(p, q, r) * d(p, q, s) < 0) & (d(r, s, p) * d(r, s, q) < 0)


def settle(items, F, w, h, seed=1):
    """items: [(width, height, [boxes it belongs to], weight of the distance)] -> [(x, y, line)], the cost, how many lie on each other. Every one near its part, none on another"""
    C = []
    for iw, ih, boxes, far, *fixed in items:
        side = fixed.pop() if fixed and isinstance(fixed[0], str) else ""        # l r t b: on which side of its parts the words must stand
        if fixed:                                                                # its place is given: a column of signals in the order of their pins
            x, y = fixed; d, a, e = leader((x, y, x + iw, y + ih), boxes); C.append([(0, (x, y, x + iw, y + ih), a, e, d)]); continue
        X, Y = np.meshgrid(np.arange(6., w - iw - 5, 6), np.arange(5., h - ih - 3, 5)); X, Y = X.ravel(), Y.ravel()
        gap = np.min([np.hypot(np.maximum(0, np.maximum(b[0] - X - iw, X - b[2])), np.maximum(0, np.maximum(b[1] - Y - ih, Y - b[3]))) for b in boxes], axis=0); ok = (gap >= 3) & (gap <= 260)
        if side:
            ok &= {"l": X + iw <= min(b[0] for b in boxes), "r": X >= max(b[2] for b in boxes), "t": Y + ih <= min(b[1] for b in boxes), "b": Y >= max(b[3] for b in boxes)}[side]
        X, Y, gap = X[ok], Y[ok], gap[ok]
        if not len(X):
            return None, 1e9, 99
        z = F.sums(X, Y, iw, ih) + gap * far; K, have = [], {}
        for i in np.argsort(z)[:2600]:                                           # the best of every small field: so there is a choice when two want the same place
            k = (int(X[i] // 16), int(Y[i] // 11))
            if k not in have:
                have[k] = 1; x, y = X[i], Y[i]; R = (x, y, x + iw, y + ih); d, a, e = leader(R, boxes); K.append((z[i] + .5 * F.under(a, e) + (0 if min(abs(a[0] - e[0]), abs(a[1] - e[1])) < 2 else 5 + .04 * d) + (4 if d > 11 else 0), R, a, e, d))
                if len(K) == 150:
                    break
        K.sort(key=lambda q: q[0]); C.append(K)
    own = [np.array([k[0] for k in K]) for K in C]; R = [np.array([k[1] for k in K]) for K in C]; A = [np.array([k[2] for k in K]) for K in C]; E = [np.array([k[3] for k in K]) for K in C]; L = [np.array([k[4] > 9 for k in K]) for K in C]; n = len(C); cost = [[None] * n for _ in range(n)]; hits = [[None] * n for _ in range(n)]

    def cuts(i, j):                                                              # the line of i runs through the words of j
        r = R[j]; g = [-3, -2, 3, 2]; r = r + g; return L[i][:, None] & (crossing(A[i], E[i], r[:, [0, 1]], r[:, [2, 3]]) | crossing(A[i], E[i], r[:, [0, 3]], r[:, [2, 1]]))
    for i in range(n):
        for j in range(i):
            p, q = R[i][:, None], R[j][None]; hit = (p[..., 0] < q[..., 2] + 7) & (q[..., 0] < p[..., 2] + 7) & (p[..., 1] < q[..., 3] + 5) & (q[..., 1] < p[..., 3] + 5)
            z = 4000. * hit + 700. * (cuts(i, j) | cuts(j, i).T) + 500. * (L[i][:, None] & L[j][None] & crossing(A[i], E[i], A[j], E[j])) - 4. * ((abs(p[..., 0] - q[..., 0]) < 1) | (abs(p[..., 2] - q[..., 2]) < 1))
            cost[i][j], cost[j][i], hits[i][j] = z, z.T, hit
    rnd = np.random.default_rng(seed); best, out = 1e12, None
    for turn in range(40):
        S = [0 if turn == 0 else int(rnd.integers(0, min(len(own[i]), 1 + turn))) for i in range(n)]
        for sweep in range(14):
            moved = 0
            for i in rnd.permutation(n) if turn else np.argsort([-k[0][0] - it[0] * .05 for k, it in zip(C, items)]):
                z = own[i] + sum(cost[i][j][:, S[j]] for j in range(n) if j != i) if n > 1 else own[i]; c = int(np.argmin(z)); moved += c != S[i]; S[i] = c
            if not moved:
                break
        z = sum(own[i][S[i]] for i in range(n)) + sum(cost[i][j][S[i], S[j]] for i in range(n) for j in range(i))
        if z < best:
            best, out = z, S
    return [(C[i][out[i]][1][0], C[i][out[i]][1][1], *C[i][out[i]][2:]) for i in range(n)], best, sum(int(hits[i][j][out[i], out[j]]) for i in range(n) for j in range(i))


class Plan:
    def __init__(self, brd):
        self.b = brd; self.c = brd.c; self.last = brd.last

    def web(self, net):
        """the copper of a net as points and what joins them: [(layer, x, y)], {point: [(point, length)]}, in 0.01 mm"""
        c, S = self.c, 12; grid, near, pts, E = {}, collections.defaultdict(list), [], collections.defaultdict(list)

        def add(l, x, y):
            k = (l, round(x), round(y))
            if k not in grid:
                grid[k] = len(pts); pts.append((l, x, y)); near[l, int(x // S), int(y // S)].append(grid[k])
            return grid[k]

        def tie(i, j, z):
            E[i].append((j, z)); E[j].append((i, z))
        for l, tw, *rest in c["tracks"].get(net, []):
            P = rest[-1]; old = None
            for i in range(0, len(P) - 2, 2):
                d = math.hypot(P[i + 2] - P[i], P[i + 3] - P[i + 1]); n = max(1, math.ceil(d / 6))
                for j in range(n + 1):
                    q = add(l, P[i] + (P[i + 2] - P[i]) * j / n, P[i + 1] + (P[i + 3] - P[i + 1]) * j / n)
                    if old is not None and old != q:
                        tie(old, q, math.dist(pts[old][1:], pts[q][1:]))
                    old = q
        for v in c["vias"].get(net, []):
            V = [add(l, v[0], v[1]) for l in range(len(c["layers"]))]
            for q in V[1:]:
                tie(V[0], q, 30)
        for i, (l, x, y) in enumerate(pts):                                      # what touches
            for u in (-1, 0, 1):
                for v in (-1, 0, 1):
                    for j in near[l, int(x // S) + u, int(y // S) + v]:
                        if j < i and math.dist(pts[j][1:], (x, y)) < 9:
                            tie(i, j, math.dist(pts[j][1:], (x, y)) + .5)
        return pts, E, add, tie

    def tip(self, r, p):
        """where a line from the words meets a pad: at its outer end, so the number of the part stays free"""
        q = self.c["parts"][self.b.at[r]]; dx, dy = p[2] - (q[2] + q[4]) / 2, p[3] - (q[3] + q[5]) / 2; u, v = abs(dx) / (q[4] - q[2] or 1), abs(dy) / (q[5] - q[3] or 1)
        return (p[2] / 100, p[3] / 100) if max(u, v) < .1 else ((p[2] + math.copysign(p[4] * .32, dx)) / 100, p[3] / 100) if u >= v else (p[2] / 100, (p[3] + math.copysign(p[5] * .32, dy)) / 100)

    def tree(self, net, refs, pins=None):
        """the copper of a signal between the parts of the page: one tree, no piece of it twice -> [[(x mm, y mm), ...]]. pins: only these, the ones the sheet shows"""
        P = [p for r in refs for n, p in self.b.pads[self.b.at[r]] if n == net and (pins is None or f"{r}.{p[1]}" in pins)]
        if len(P) < 2:
            return []
        pts, E, add, tie = self.web(self.b.net(net)); knots = []
        for p in P:
            K = {add(l, p[2], p[3]) for l in (range(len(self.c["layers"])) if p[8] < 0 else [p[8]])}
            for i in list(K):
                for j, (l, x, y) in enumerate(pts):
                    if l == pts[i][0] and j != i and abs(x - p[2]) < p[4] / 2 + 3 and abs(y - p[3]) < p[5] / 2 + 3:
                        tie(i, j, math.dist((x, y), (p[2], p[3])))
            knots.append(K)
        have, left, out = set(knots[0]), list(range(1, len(P))), []
        while left:
            goal = {i: q for q in left for i in knots[q]}; D = dict.fromkeys(have, 0.); back = {}; H = [(0., i) for i in have]; heapq.heapify(H); end = None
            while H:
                z, i = heapq.heappop(H)
                if i in goal:
                    end = i; break
                if z <= D[i]:
                    for j, y in E[i]:
                        if z + y < D.get(j, 1e9):
                            D[j] = z + y; back[j] = i; heapq.heappush(H, (z + y, j))
            if end is None:                                                      # joined by a plane or not laid yet: the sheet tells it
                left.pop(0); continue
            W = [end]
            while W[-1] in back:
                W.append(back[W[-1]])
            have |= set(W) | knots[goal[end]]; left.remove(goal[end]); W = [(pts[i][1] / 100, pts[i][2] / 100) for i in W[::-1]]; line = W[:1]
            for p, q in zip(W[1:], W[2:] + [None]):                              # only the corners
                o = line[-1]
                if q is None or abs((p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])) > .02 * math.dist(o, q) + 1e-6:
                    line.append(p)
            out.append(line)
        return out

    def picture(self, key, sheet, face, say, num=None, way=(), marks=(), box=None, top=30, w=744, h=494, pad=1.0, skip=(), ports=1, field=(), bare=0, land=0, far=.22, near=(), col=None, room=(0, 0, 0, 0), foot=1, flags=()):
        """sheet: the drawing of the page, its parts and the words at its wires. say: {parts: what they do}. marks: [(x mm, y mm) or "U201.4", words, net, number, 1 in / -1 out]: where the current comes from and goes to.
        way: [(net, [(x mm, y mm), ...]) or ("U404.6", "U405.1")]. skip: nets without a line and words of wires without a tag. field: supplies that lie as a sheet inside the board.
        foot: what goes to the slot stands in a row under the card. flags: [("U404.1 U404.2", words, small words)]: one flag for several pins"""
        c, B, num = self.c, self.b, num or {}; refs = [r for r in sheet.refs if r != "J101"]; way = [q if isinstance(q[1], list) else B.track(*q) for q in way]; part = lambda r: c["parts"][B.at[r]]
        for r in (*say, *near):
            refs += [q for q in r.split() if q not in refs]
        at = lambda q: next(p[2:4] for _, p in B.pads[B.at[q.rsplit(".", 1)[0]]] if str(p[1]) == q.rsplit(".", 1)[1]); marks = [(tuple(v / 100 for v in at(m[0])) if isinstance(m[0], str) else m[0], *m[1:]) for m in marks]
        X0 = [part(r)[2] / 100 for r in refs] + [x for _, P in way for x, _ in P] + [m[0][0] for m in marks]; X1 = [part(r)[4] / 100 for r in refs] + [x for _, P in way for x, _ in P] + [m[0][0] for m in marks]
        Y0 = [part(r)[3] / 100 for r in refs] + [y for _, P in way for _, y in P] + [m[0][1] for m in marks]; Y1 = [part(r)[5] / 100 for r in refs] + [y for _, P in way for _, y in P] + [m[0][1] for m in marks]
        box = box or [min(X0) - pad - room[0], min(Y0) - pad - room[1], max(X1) + pad + room[2], max(Y1) + pad + room[3]]; low = 34; hh = h - low
        slot = [m for m in marks if foot and m[0][1] > FINGERS]; under = 22 + max([(16 if len(m) > 5 else 18) * len(m[1].split("|")) + 9 + 13 * len(m[5].split("|") if len(m) > 5 and m[5] else []) for m in slot], default=-22)              # what goes to the slot or comes from it stands in a row under the card
        if slot:
            box[3] = c["h"] / 100
        said = {q for r in say for q in r.split()}; tags = list(marks); have = {m[2] for m in marks}; seen = set()
        for q in sheet.ports if ports else ():
            words, net, sub, way_in = q; pads = [(r, p) for r in refs for n, p in B.pads[B.at[r]] if n == net]
            if net in have or (words, net) in seen or words in skip or net in skip or not pads:
                continue
            seen.add((words, net)); tags.append(([self.tip(r, p) for r, p in pads], words, net, None, way_in, sub))
        for pins, words, sub in flags:
            L = [(q.rsplit(".", 1)[0], next((n, p) for n, p in B.pads[B.at[q.rsplit(".", 1)[0]]] if str(p[1]) == q.rsplit(".", 1)[1])) for q in pins.split()]; tags.append(([self.tip(r, p) for r, (_, p) in L], words, L[0][1][0], None, 1, sub))
        signals = {n: self.tree(n, refs, sheet.pin) for n in sheet.nets if Sheet.tone(n) in ("sig", "sw") and n != "GND" and not n.startswith("unconnected-") and n not in skip}
        L = [q for T in signals.values() for P in T for q in P]                  # room for the lines too, if that does not make everything small
        if L:
            b = [min(box[0], min(x for x, _ in L) - .5), min(box[1], min(y for _, y in L) - .5), max(box[2], max(x for x, _ in L) + .5), max(box[3], max(y for _, y in L) + .5)]; fit = lambda b: min(top, (w - 24) / (b[2] - b[0]), (hh - 16 - under) / (b[3] - b[1])); box = b if fit(b) > .8 * fit(box) else box
        best, cost = None, 1e12
        for step in range(13):                                                   # as large as it can be: a smaller picture must be worth it
            k = min(top, (w - 24) / (box[2] - box[0]), (hh - 16 - under) / (box[3] - box[1])) * .94 ** step; got = self.lay(box, k, w, hh, refs, say, num, way, tags, signals, said, far, field, land, col, under)
            if got:
                z = got[0] + len(got[7]) * (SMALL * step + 9 * max(0, 9 - k))
                if os.environ.get("TALK"):
                    print(key, step, f"k {k:.1f} cost {got[0]:.0f} bad {got[-1]} with the size {z:.0f}", file=sys.stderr)
                best, cost = (got, z) if z < cost else (best, cost)
                if cost < len(got[7]) * SMALL * (step + 1):
                    break
        assert best, (key, "the words find no place")
        self.bad = best[-1]; return self.draw(key, face, w, h, low, refs, say, num, way, tags, field, bare, land, *best[1:-1])

    def lay(self, box, k, w, hh, refs, say, num, way, tags, signals, said, far, field, land, col=None, under=0):
        """one size: where everything stands and where the words go"""
        c, B = self.c, self.b; cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2; pt = lambda x, y: (w / 2 + (x - cx) * k, hh / 2 + (y - cy) * k)
        y0, y1 = pt(0, 0)[1], pt(0, c["h"] / 100)[1]                              # no empty place above the card or below it
        if under:
            cy += (y1 - (hh - under)) / k
        elif y1 - y0 < hh - 50:
            cy = c["h"] / 200
        elif y0 > 26:
            cy += (y0 - 26) / k
        elif y1 < hh - 12:
            cy -= (hh - 12 - y1) / k
        F = Field(w, hh); spot = {}
        for r in refs:
            i = B.at[r]; P = [p for _, p in B.pads[i]]; q = c["parts"][i]; a, b = pt(q[2] / 100, q[3] / 100), pt(q[4] / 100, q[5] / 100)
            spot[r] = [min([a[0]] + [pt((p[2] - p[4] / 2) / 100, 0)[0] for p in P]), min([a[1]] + [pt(0, (p[3] - p[5] / 2) / 100)[1] for p in P]), max([b[0]] + [pt((p[2] + p[4] / 2) / 100, 0)[0] for p in P]), max([b[1]] + [pt(0, (p[3] + p[5] / 2) / 100)[1] for p in P])]
            F.rect(spot[r][0] - 2, spot[r][1] - 2, spot[r][2] + 2, spot[r][3] + 2, 70)
        inside = lambda P: all(2 < x < w - 2 and 2 < y < hh - 2 for x, y in (pt(*p) for p in P)); signals = {n: [P for P in T if inside(P)] for n, T in signals.items()}
        for n, T in signals.items():                                             # a line that would leave the picture is not drawn: the sheet tells it
            for P in T:
                F.line([pt(*p) for p in P], 1, 5)
        for n, P in way:
            F.line([pt(*p) for p in P], 6, 26)
        for e in c["edge"]:                                                      # the edge of the card runs through no words
            F.line([pt(e[i] / 100, e[i + 1] / 100) for i in range(0, len(e), 2)], 1, 2.5)
        items, who = [], []
        frame = {q: [min(spot[r][0] for r in q.split()) - 5, min(spot[r][1] for r in q.split()) - 5, max(spot[r][2] for r in q.split()) + 5, max(spot[r][3] for r in q.split()) + 5] for q in say if " " in q}
        for q, words in say.items():
            t = words.split("|"); iw = max([width(z, ROLE) + (22 if i == 0 and q.split()[0] in num else 0) for i, z in enumerate(t)] + [width(self.tag(q), CODE, 400)]); items.append((iw + 2, 16 * len(t) + 16, [frame.get(q) or spot[q]], far)); who.append(("say", q))
        for i, m in enumerate(tags):
            t = m[1].split("|"); sub = m[5].split("|") if len(m) > 5 and m[5] else []; tw = max(width(z, 14 if m[3] or i < 99 and len(m) < 6 else 12.5) for z in t) + 18; iw = max([tw] + [width(z, 11.5, 400) for z in sub]) + (24 if m[3] else 0); P = m[0] if isinstance(m[0], list) else [m[0]]
            items.append((iw, (18 if len(m) < 6 else 16) * len(t) + 9 + 13 * len(sub), [[*pt(x, y), *pt(x, y)] for x, y in P], far)); who.append(("tag", i))
        if col is not None:                                                      # the signals of one side stand in a column, in the order of their pins
            big = max(spot.values(), key=lambda b: (b[2] - b[0]) * (b[3] - b[1]))[0]; Q = sorted((min(y for _, y, *_ in items[i][2]), i) for i, q in enumerate(who) if q[0] == "tag" and min(b[0] for b in items[i][2]) < big); edge = min(b[0] for b in spot.values()) - col; Z = [[y - items[i][1] / 2, i] for y, i in Q]; gap = 6
            for _ in range(200):
                for a, b in zip(Z, Z[1:]):
                    d = a[0] + items[a[1]][1] + gap - b[0]
                    if d > 0:
                        a[0] -= d / 2; b[0] += d / 2
            top = min(0, hh - 6 - Z[-1][0] - items[Z[-1][1]][1]); top += max(0, 6 - Z[0][0] - top)
            for y, i in Z:
                items[i] = (*items[i][:4], edge - items[i][0], y + top)
        lanes = {}
        if under:
            bottom = pt(0, c["h"] / 100)[1]; Q = sorted((m[0][0], i) for i, m in enumerate(tags) if not isinstance(m[0], list) and m[0][1] > FINGERS); first = len(items) - len(tags); mid = spread([(pt(x, 0)[0], items[first + i][0] + 8) for x, i in Q], 4, w - 4)
            for (x, i), m, n in zip(Q, mid, stairs([(pt(x, 0)[0], m) for (x, _), m in zip(Q, mid)])):
                it = items[first + i]; items[first + i] = (*it[:4], m - it[0] / 2, bottom + 20); lanes[i] = (m, bottom + 5 + 6 * n)
        side = lambda r: c["parts"][B.at[r]][1]; cover = lambda a, b: max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1])); hidden = {r for r in refs if any(q != r and side(q) != side(r) and cover(spot[r], spot[q]) > .12 * (spot[r][2] - spot[r][0]) * (spot[r][3] - spot[r][1]) for q in refs)}
        small = [r for r in refs if r not in said and (r in hidden or not self.fits(r, spot[r]))]
        for r in small:
            items.append((width(r, 11) + 2, 13, [spot[r]], .8)); who.append(("ref", r))
        if land:
            for r, b, *q in c["parts"]:
                if r not in refs and r != "J101" and (q[2] - q[0]) * (q[3] - q[1]) > 2e5:
                    (x, y), (u, v) = pt(q[0] / 100, q[1] / 100), pt(q[2] / 100, q[3] / 100); F.rect(x, y, u, v, .6)
        F.close(); where, z, bad = settle(items, F, w, hh)
        return (z + 2000 * bad, k, cx, cy, spot, frame, who, items, where, signals, hidden, lanes, bad) if where else None

    @staticmethod
    def tag(q):
        return span(q.split()) if " " in q else code(q)

    @staticmethod
    def fits(r, b):
        a, z = max(b[2] - b[0], b[3] - b[1]), min(b[2] - b[0], b[3] - b[1]); return min(13.5, z * .8, (a - 3) / width(r, 1)) >= 8.6

    def draw(self, key, face, w, h, low, refs, say, num, way, tags, field, bare, land, k, cx, cy, spot, frame, who, items, where, signals, hidden, lanes):
        c, B = self.c, self.b; hh = h - low; out = []; used = set(); pt = lambda x, y: (round(w / 2 + (x - cx) * k, 1), round(hh / 2 + (y - cy) * k, 1)); X = lambda v: pt(v / 100, 0)[0]; Y = lambda v: pt(0, v / 100)[1]; S = lambda v: round(v / 100 * k, 1)
        sees = lambda b: X(b[2]) > -60 and X(b[0]) < w + 60 and Y(b[3]) > -40 and Y(b[1]) < h; path = lambda p, z=0: "M" + "L".join(f"{X(p[i])} {Y(p[i + 1])}" for i in range(0, len(p), 2)) + ("z" if z else "")
        out.append(f'<path class="pcb" d="{"".join(path(e, 1) for e in c["edge"])}"/>'); own = {B.at[r] for r in refs}; lit = set(sheet_nets(refs, B)); slot = B.at["J101"]
        shade = "".join(f"M{X(q[0])} {Y(q[1])}H{X(q[2])}V{Y(q[3])}H{X(q[0])}z" for i, (r, b, *q) in enumerate(c["parts"]) if i not in own and b == face and r != "J101" and sees(q)); out.append(f'<path class="shade" d="{shade}"/>')
        foot = [(n, p) for n, p in B.pads[slot] if (p[8] < 0 or p[8] == (self.last if face else 0)) and sees([p[2] - 1, p[3] - 1, p[2] + 1, p[3] + 1])]
        mine = {n for n, _ in way} | {m[2] for m in tags}
        out.append(f'<path class="shade f" d="{"".join(B.pad(p, X, Y, S) for n, p in foot if n not in mine)}"/>'); g = "".join(f'<path class="pad t-{Sheet.tone(n)}" d="{B.pad(p, X, Y, S)}"/>' for n, p in foot if n in mine); out.append(f'<g class="part" data-r="J101">{g}</g>' if g else "")
        for n in field:
            m = B.net(n); t = Sheet.tone(n); g = "".join(f'<path class="sheet" d="{"".join(path(r, 1) for r in R)}"/>' for l, *R in c["areas"].get(m, []) if 0 < l < self.last); out.append(f'<g class="net t-{t}" data-n="{escape(n)}">{g}</g>')
        for n, T in sorted(signals.items()):
            if T:
                d = "".join(lead.curve([pt(*p) for p in P], 5) for P in T); out.append(f'<g class="net t-{Sheet.tone(n)}" data-n="{escape(n)}"><path class="hit" d="{d}"/><path class="wire" d="{d}"/></g>'); used.add(Sheet.tone(n))
        ways = [(n, [pt(*q) for q in P]) for n, P in way]
        if ways:
            out.append("".join(f'<path class="wayb" d="{lead.curve(P, 9)}"/>' for _, P in ways)); used |= {Sheet.tone(n) for n, _ in ways}
            for n in dict.fromkeys(n for n, _ in ways):
                d = "".join(lead.curve(P, 9) for m, P in ways if m == n); out.append(f'<g class="net t-{Sheet.tone(n)}" data-n="{escape(n)}"><path class="hit" d="{d}"/><path class="way{" s" if Sheet.tone(n) == "sig" else ""}" d="{d}"/></g>')
        over = []; body = {}
        for r in sorted(refs, key=lambda r: -(spot[r][2] - spot[r][0]) * (spot[r][3] - spot[r][1])):
            i = B.at[r]; _, b, *q = c["parts"][i]; back = b != face; x0, y0, x1, y1 = X(q[0]), Y(q[1]), X(q[2]), Y(q[3]); body[r] = [x0, y0, x1, y1]; pads = ""
            for n, p in B.pads[i]:
                t = "gnd" if n == "GND" else Sheet.tone(n); off = n.startswith("unconnected-") or not n; pads += f'<path class="pad {"off" if off else "minus" if t == "gnd" else "t-" + t}" d="{B.pad(p, X, Y, S)}"/>'; used |= set() if off else {t}
            used |= {"back"} if back else set(); rim = "" if r[:2] == "TP" else f'<rect class="body" x="{x0}" y="{y0}" width="{x1 - x0:.1f}" height="{y1 - y0:.1f}" rx="2.5"/>'
            out.append(f'<g class="part{" back" if back else ""}" data-r="{r}"><rect class="hit" x="{spot[r][0] - 3:.1f}" y="{spot[r][1] - 3:.1f}" width="{spot[r][2] - spot[r][0] + 6:.1f}" height="{spot[r][3] - spot[r][1] + 6:.1f}"/>{rim}{pads}</g>')
            if r[:2] != "TP" and r not in hidden and self.fits(r, spot[r]):
                over.append(self.name(r, body[r], spot[r], [p for _, p in B.pads[i]], X, Y))
        if ways:                                                                 # the heads of the arrows: in the middle of every free piece of the way
            used.add("way"); dark = [[b[0] - 7, b[1] - 7, b[2] + 7, b[3] + 7] for b in spot.values()]
            for n, P in ways:
                D = []
                for a, b in zip(P, P[1:]):
                    l = math.dist(a, b)
                    for i in range(int(l / 3) + 1):
                        f = min(1, i * 3 / l) if l else 0; D.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, (b[0] - a[0]) / (l or 1), (b[1] - a[1]) / (l or 1), min(i * 3, l - i * 3) > 7))
                run = []
                for q in D + [None]:
                    if q and q[4] and not any(d[0] < q[0] < d[2] and d[1] < q[1] < d[3] for d in dark) and (not run or math.dist(run[-1][:2], q[:2]) < 30):
                        run.append(q)
                    else:
                        if len(run) > 3:
                            m = max(1, len(run) // 55)
                            over += [arrow(*run[int(len(run) * (j + .5) / m)][:4]) for j in range(m)]
                        run = [q] if q and q[4] and not any(d[0] < q[0] < d[2] and d[1] < q[1] < d[3] for d in dark) else []
        out += [f'<rect class="pair" x="{b[0]:.1f}" y="{b[1]:.1f}" width="{b[2] - b[0]:.1f}" height="{b[3] - b[1]:.1f}" rx="6"/>' for b in frame.values()] + over
        for (kind, q), (iw, ih, boxes, *_), (x, y, a, e, d) in zip(who, items, where):
            right = x >= max(b[2] for b in boxes) - 6; left = x + iw <= min(b[0] for b in boxes) + 6; line = f'<path class="leadb" d="M{a[0]:.1f} {a[1]:.1f}L{e[0]:.1f} {e[1]:.1f}"/><path class="lead" d="M{a[0]:.1f} {a[1]:.1f}L{e[0]:.1f} {e[1]:.1f}"/><circle class="dot" cx="{e[0]:.1f}" cy="{e[1]:.1f}" r="2.4"/>' if d > 11 else ""
            if kind == "ref":
                out.append(f'<g class="call" data-r="{q}"><text class="code" x="{x + iw / 2:.1f}" y="{y + 10.5:.1f}" font-size="11" text-anchor="middle">{q}</text></g>')
            elif kind == "say":
                t = say[q].split("|"); nr = num.get(q.split()[0]); an, tx = ("start", x) if right or not left and 0 else ("end", x + iw) if left else ("middle", x + iw / 2); first = width(t[0], ROLE); b = ""
                if nr:
                    bx = x + 9 if an == "start" else x + iw - first - 13 if an == "end" else x + iw / 2 - first / 2 - 2; b = badge(bx, y + 8.5, nr)
                row = lambda i: tx + (22 if an == "start" and nr and i == 0 else 11 if an == "middle" and nr and i == 0 else 0)
                out.append(f'<g class="call" data-r="{q}">{line}{b}' + "".join(f'<text class="role" x="{row(i):.1f}" y="{y + 13 + 16 * i:.1f}" font-size="{ROLE}" font-weight="600" text-anchor="{an}">{escape(z)}</text>' for i, z in enumerate(t)) + f'<text class="code" x="{tx:.1f}" y="{y + 12.5 + 16 * len(t):.1f}" font-size="{CODE}" text-anchor="{an}">{escape(self.tag(q))}</text></g>')
            else:
                m = tags[q]; t = m[1].split("|"); sub = m[5].split("|") if len(m) > 5 and m[5] else []; big = len(m) < 6; fs = 14 if big else 12.5; lh = 18 if big else 16; nr = m[3]; n = m[2]; tw = max(width(z, fs) for z in t) + 18; th = lh * len(t) + 9; bx = x + (24 if nr and not left else 0) if left or right or nr else x + (iw - tw) / 2; bx = x + iw - tw if left and not nr else x if left else bx; bx = x + (iw - tw) / 2 if not nr and iw > tw else bx
                R = (bx, y, bx + tw, y + th); d, a, e = (lambda b: (math.dist(*lead2(R, b)), *lead2(R, b)))(min(boxes, key=lambda b: math.dist(lead2(R, b)[0], lead2(R, b)[1]))); u, v = ((e[0] - a[0]) / (d or 1), (e[1] - a[1]) / (d or 1)); tone = Sheet.tone(n); way_in = m[4] if len(m) > 4 else 0
                line = f'<path class="tieb" d="M{a[0]:.1f} {a[1]:.1f}L{e[0]:.1f} {e[1]:.1f}"/><path class="tie" d="M{a[0]:.1f} {a[1]:.1f}L{e[0]:.1f} {e[1]:.1f}"/><circle class="tip" cx="{e[0]:.1f}" cy="{e[1]:.1f}" r="3.6"/>'
                if q in lanes:                                                   # to the slot: down from the contact, aside, down to the words
                    m_, ly = lanes[q]; m_ = e[0] if abs(m_ - e[0]) < 2.5 else m_; P = [e, (m_, y)] if m_ == e[0] else [e, (e[0], ly), (m_, ly), (m_, y)]; s_ = lead.curve(P, 4); line = f'<path class="tieb" d="{s_}"/><path class="tie" d="{s_}"/><circle class="tip" cx="{e[0]:.1f}" cy="{e[1]:.1f}" r="3.6"/>'
                out.append(f'<g class="port t-{tone}" data-n="{escape(n)}">{line}<rect class="tag" x="{bx:.1f}" y="{y:.1f}" width="{tw:.1f}" height="{th}" rx="5"/>' + "".join(f'<text x="{bx + tw / 2:.1f}" y="{y + (18 if big else 15.5) + lh * i:.1f}" font-size="{fs}" font-weight="600" text-anchor="middle">{escape(z)}</text>' for i, z in enumerate(t))
                           + "".join(f'<text class="code" x="{bx + tw / 2:.1f}" y="{y + th + 11 + 13 * i:.1f}" font-size="11.5" text-anchor="middle">{escape(z)}</text>' for i, z in enumerate(sub)) + (badge(x + iw - 9 if left else x + 9, y + th / 2, nr) if nr else "") + "</g>"); used.add(tone)
        side = "обратная сторона" if face else "лицевая сторона"; f = 84 / c["w"]; lw, lh = 84, c["h"] * f; lx = w - lw - 12; room = lx - width(side, 12, 400) - 34; chips, x, row = [], 14, 0
        if any(r[:2] == "TP" for r in refs):
            used.add("tp")
        for q, words in (*HUES, ("tp", "место для измерения"), ("back", "деталь на обороте")):
            if q in used:
                n = 25 + width(words, 12, 400) + 16
                if x + n > room:
                    x, row = 14, row + 1
                chips.append((q, words, x, row)); x += n
        y0 = hh + 17 - 9 * (row > 0); out.append(f'<rect class="strip" x="-400" y="{hh}" width="{w + 800}" height="{low + 300}"/>')
        for q, words, x, r in chips:
            y = y0 + 18 * r; i = f'<circle class="tpc" cx="{x + 7.5:.1f}" cy="{y}" r="5.5"/>' if q == "tp" else f'<rect class="lgh" x="{x:.1f}" y="{y - 5.5}" width="18" height="11" rx="2"/>' if q == "back" else f'<rect class="hue{" minus" if q == "gnd" else " t-" + q}" x="{x:.1f}" y="{y - 5.5}" width="16" height="11" rx="2"/>'
            out.append(f'{i}<text class="lg" x="{x + 23:.1f}" y="{y + 4.2:.1f}" font-size="12">{words}</text>')
        y = hh + low / 2; ly = y - lh / 2; a0, b0, a1, b1 = max(0, cx - w / 2 / k), max(0, cy - hh / 2 / k), min(c["w"] / 100, cx + w / 2 / k), min(c["h"] / 100, cy + hh / 2 / k); f *= 100
        out.append(f'<g class="loc"><rect class="lb" x="{lx}" y="{ly:.1f}" width="{lw}" height="{lh:.1f}" rx="2"/><rect class="lv" x="{lx + a0 * f:.1f}" y="{ly + b0 * f:.1f}" width="{(a1 - a0) * f:.1f}" height="{(b1 - b0) * f:.1f}"/><text x="{lx - 9}" y="{y + 4:.1f}" font-size="12" text-anchor="end">{side}</text></g>')
        return f'<svg class="brd plan" viewBox="0 0 {w} {h}" data-face="{face}" role="img" aria-label="Плата">{"".join(out)}</svg>'

    def show(self, page, b):
        """the picture of one page: a piece of the card with its parts, or the whole card"""
        b = dict(b); self.bad = 0
        if b.get("crowd"):
            return self.crowd(**{k: v for k, v in b.items() if k != "crowd"})
        return self.card(**{k: v for k, v in b.items() if k != "card"}) if b.get("card") else self.picture(sheet=page["sch"], **b)

    def card(self, key, face, up=(), down=(), title="", w=744, h=250, land=6, lines=(), field=(), dots=(), cut=None, gap=30, source=None):
        """the whole card. up and down: [(part or (x mm, y mm), words, small words, net for the colour)]: the words above and below the card, each tied to its place; dots: places with a name but without a line; lines: nets drawn between the parts; field: a supply that lies as a sheet inside the board; cut: only this strip of the card, from y to y mm"""
        c, B = self.c, self.b; k = (w - 20) / (c["w"] / 100); c0, c1 = (cut[0], min(cut[1], c["h"] / 100)) if cut else (0, c["h"] / 100); H = (c1 - c0) * k; out = []; LINE, SUB, BOLD = 16, 14, 13; X = lambda v: round(10 + v / 100 * k, 1); S = lambda v: round(v / 100 * k, 1)
        part = lambda r: c["parts"][B.at[r]]; rows = []; self.bad = 0
        for L in (up, down):
            R = []
            for ref, words, sub, net in L:
                if isinstance(ref, str):
                    q = part(ref); x, y = (q[2] + q[4]) / 200, (q[3] + q[5]) / 200; own = [p for n, p in B.pads[B.at[ref]] if n and not n.startswith("unconnected-")]; net = net or next((n for n, _ in B.pads[B.at[ref]] if n != "GND"), "GND")
                else:
                    x, y = ref
                W = words.split("|"); Z = sub.split("|") if sub else []; R.append([10 + x * k, (y - c0) * k, W, Z, net, ref, max([width(z, BOLD) for z in W] + [width(z, 11.5, 400) for z in Z]) + 10, 0, 0])
            R.sort(key=lambda q: q[0]); rows.append(R)
            block = [[q[0], q[6], 1, [q]] for q in R]; done = []                  # every label over its place, pushed aside only as far as it must be
            for b in block:
                done.append([b[0], b[1], [b[3][0]]])
                while len(done) > 1 and done[-2][0] + done[-2][1] / 2 > done[-1][0] - done[-1][1] / 2:
                    z = done.pop(); a = done.pop(); Q = a[2] + z[2]; tw = a[1] + z[1]; want = []; s = 0
                    for q in Q:
                        want.append(q[0] - s - q[6] / 2); s += q[6]
                    left = sum(want) / len(want); done.append([left + tw / 2, tw, Q])
            for m, tw, Q in done:
                s = min(max(m - tw / 2, 2), w - 2 - tw)
                for q in Q:
                    q[7] = s + q[6] / 2; s += q[6]
            for a, b in zip(R, R[1:]):                                            # the row may be pushed against the edge of the picture
                if b[7] - b[6] / 2 < a[7] + a[6] / 2 - .5:
                    b[7] = a[7] + a[6] / 2 + b[6] / 2
            over = max((q[7] + q[6] / 2 for q in R), default=0) - (w - 2)
            if over > 0:
                for q in R[::-1]:
                    lim = (w - 2 if q is R[-1] else R[R.index(q) + 1][7] - R[R.index(q) + 1][6] / 2) - q[6] / 2; q[7] = min(q[7], lim)
            self.bad += sum(q[7] - q[6] / 2 < 0 for q in R)
        tall = [max([len(q[2]) * LINE + len(q[3]) * SUB for q in R], default=0) for R in rows]; head = 26 if title else 6
        top = head + tall[0] + (gap if up else 4); Y = lambda v: round(top + (v / 100 - c0) * k, 1); bottom = top + H; h = max(h, int(bottom + (gap + tall[1] if down else 0) + 8))
        path = lambda p, z=0: "M" + "L".join(f"{X(p[i])} {Y(p[i + 1])}" for i in range(0, len(p), 2)) + ("z" if z else ""); named = {q[5] for R in rows for q in R if isinstance(q[5], str)} | {d for d in dots if isinstance(d, str)}
        if cut:
            out.append(f'<clipPath id="cut-{key}"><rect x="0" y="{top:.1f}" width="{w}" height="{H:.1f}"/></clipPath><g clip-path="url(#cut-{key})">')
        out.append(f'<path class="pcb" d="{"".join(path(e, 1) for e in c["edge"])}"/>')
        for n in field:
            m = B.net(n); g = "".join(f'<path class="sheet" d="{"".join(path(r, 1) for i, r in enumerate(Q) if i == 0 or area(r) > 2.5e5)}"/>' for l, *Q in c["areas"].get(m, []) if 0 < l < self.last and area(Q[0]) > 1e5); out.append(f'<g class="net t-{Sheet.tone(n)}" data-n="{escape(n)}">{g}</g>')
        out.append('<path class="shade" d="' + "".join(f"M{X(q[0])} {Y(q[1])}H{X(q[2])}V{Y(q[3])}H{X(q[0])}z" for r, b, *q in c["parts"] if b == face and r != "J101" and r not in named) + '"/>')
        slot = B.at["J101"]; foot = [(n, p) for n, p in B.pads[slot] if p[8] < 0 or p[8] == (self.last if face else 0)]; lit = {q[4] for R in rows for q in R if not isinstance(q[5], str)}
        out.append('<path class="shade f" d="' + "".join(B.pad(p, X, Y, S) for n, p in foot if n not in lit) + '"/><g class="part" data-r="J101">' + "".join(f'<path class="pad t-{Sheet.tone(n)}" d="{B.pad(p, X, Y, S)}"/>' for n, p in foot if n in lit) + "</g>")
        for r, b, *q in c["parts"]:                                               # the largest parts keep their names: by them the place is found on the real card
            if b == face and r != "J101" and r not in named and (q[2] - q[0]) * (q[3] - q[1]) > land * 1e5 and S(q[2] - q[0]) > width(r, 10.5, 400) + 4 and c0 < (q[1] + q[3]) / 200 - 1 and (q[1] + q[3]) / 200 + 1 < c1:
                out.append(f'<text class="landm" x="{(X(q[0]) + X(q[2])) / 2:.1f}" y="{(Y(q[1]) + Y(q[3])) / 2 + 3.6:.1f}" font-size="10.5" text-anchor="middle">{r}</text>')
        if cut:
            zig = lambda y: "M" + "L".join(f"{x:.1f} {y + (4 if i % 2 else 0):.1f}" for i, x in enumerate(np.arange(8, w - 4, 9))); out.append("</g>" + "".join(f'<path class="torn" d="{zig(y)}"/>' for y, on in ((top - 2, c0 > 0), (bottom - 2, c1 < c["h"] / 100 - .5)) if on))
        refs = [r for r in named]
        for n in lines:
            d = "".join(lead.curve([(X(x * 100), Y(y * 100)) for x, y in P], 5) for P in self.tree(n, refs)); out.append(f'<g class="net t-{Sheet.tone(n)}" data-n="{escape(n)}"><path class="hit" d="{d}"/><path class="wire" d="{d}"/></g>')
        marks = [(q[0], top + q[1]) for R in rows for q in R]; over = []
        for up_, R in zip((1, 0), rows):
            for q in R:
                x, y = q[0], top + q[1]; y0 = head + tall[0] + 6 if up_ else bottom + gap - 5; ly = top - 2 if up_ else bottom + 2; lx = q[7]
                if abs(lx - x) < 2.2:
                    lx = x
                rim = 0
                if isinstance(q[5], str) and q[5][:2] not in ("TP",) and q[5][0] != "D":
                    b = part(q[5]); rim = max(Y(b[5]) - Y(b[3]), DOT) / 2
                side = 0; far = [m for m in marks if m != (x, y) and abs(m[0] - x) < 9 and (top - 9 < m[1] < y - 2 if up_ else y + 2 < m[1] < bottom + 9)]      # another place stands in the way: round it
                if far:
                    side = min((13, -13), key=lambda s: sum(abs(m[0] - x - s) < 9 and (m[1] < y if up_ else m[1] > y) for m in marks) * 50 + abs(x + s - lx))
                xx = x + side; P = [(lx, y0), (xx, ly), (xx, y if side else y - rim if up_ else y + rim)] + ([(x, y)] if side else []); P = [p for i, p in enumerate(P) if i == 0 or p != P[i - 1]]
                d = lead.curve(P, 5); over.append(f'<path class="leadb" d="{d}"/><path class="lead" d="{d}"/>')
                z = "".join(f'<text class="role" x="{lx if 0 else q[7]:.1f}" y="{(head + tall[0] - len(q[2]) * LINE - len(q[3]) * SUB if up_ else y0 + 3) + 12 + LINE * i:.1f}" font-size="{BOLD}" font-weight="600" text-anchor="middle">{escape(s)}</text>' for i, s in enumerate(q[2]))
                z += "".join(f'<text class="code" x="{q[7]:.1f}" y="{(head + tall[0] - len(q[3]) * SUB if up_ else y0 + 3 + len(q[2]) * LINE) + 11 + SUB * i:.1f}" font-size="11.5" text-anchor="middle">{escape(s)}</text>' for i, s in enumerate(q[3]))
                z = (f'<rect class="tag" x="{q[7] - q[6] / 2 - 3:.1f}" y="{(head + tall[0] - len(q[2]) * LINE - len(q[3]) * SUB if up_ else y0 + 3) - 2:.1f}" width="{q[6] + 6:.1f}" height="{len(q[2]) * LINE + len(q[3]) * SUB + 5}" rx="5"/>' if q[5] == source else "") + z; tag = f'data-r="{q[5]}"' if isinstance(q[5], str) else f'data-n="{escape(q[4])}"'; over.append(f'<g class="call{f" t-{Sheet.tone(q[4])}" if q[5] == source else ""}" {tag}>{z}</g>')
        for up_, R in zip((1, 0), rows):
            for q in R:
                x, y = q[0], top + q[1]; t = Sheet.tone(q[4]); ref = q[5] if isinstance(q[5], str) else None
                if ref and ref[:2] != "TP" and ref[0] != "D":
                    b = part(ref); s = self.name(ref, [X(b[2]), Y(b[3]), X(b[4]), Y(b[5])], [X(b[2]), Y(b[3]), X(b[4]), Y(b[5])], [], X, Y); back = b[1] != face; s = "" if back and any(z != ref and isinstance(z, str) and part(z)[1] == face and part(z)[2] < b[4] and b[2] < part(z)[4] and part(z)[3] < b[5] and b[3] < part(z)[5] for z in named) else s
                    over.append(f'<g class="part{" back" if back else ""}" data-r="{ref}"><rect class="body" x="{x - max(S(b[4] - b[2]), DOT) / 2:.1f}" y="{y - max(S(b[5] - b[3]), DOT) / 2:.1f}" width="{max(S(b[4] - b[2]), DOT)}" height="{max(S(b[5] - b[3]), DOT)}" rx="2.5"/></g>' + s)
                elif ref and ref[0] == "D":
                    over.append(f'<g class="part" data-r="{ref}"><rect class="lamp {"bad" if Sheet.lib.part[ref][1] == "red" else "good"}" x="{x - 7:.1f}" y="{y - 5:.1f}" width="14" height="10" rx="3"/></g>')
                else:
                    over.append(f'<g class="{"part" if ref else "net t-" + t}" {"data-r" if ref else "data-n"}="{escape(ref or q[4])}"><circle class="spot t-{t}" cx="{x:.1f}" cy="{y:.1f}" r="6.5"/></g>')
        if title:
            out.append(f'<text class="role" x="12" y="17" font-size="14.5" font-weight="700">{escape(title)}</text>')
        return f'<svg class="brd plan whole" viewBox="0 0 {w} {h}" data-face="{face}" role="img" aria-label="Плата">{"".join(out + over)}</svg>'

    def crowd(self, key, face, groups, title="", source=None, w=744, at=None):
        """the whole card with many small chips that fall into groups: every chip carries the number of its group, the words stand once below the card. source: (part, words, net); at: {part: where its number goes first, 0 right, 1 above, 2 below, 3 left}"""
        c, B = self.c, self.b; k = (w - 20) / (c["w"] / 100); part = lambda r: c["parts"][B.at[r]]; top = 64; X = lambda v: round(10 + v / 100 * k, 1); Y = lambda v: round(top + v / 100 * k, 1); path = lambda p, z=0: "M" + "L".join(f"{X(p[i])} {Y(p[i + 1])}" for i in range(0, len(p), 2)) + ("z" if z else ""); S = lambda v: round(v / 100 * k, 1)
        named = [r for _, _, R in groups for r in R] + [source[0]]; out = [f'<text class="role" x="12" y="17" font-size="14.5" font-weight="700">{escape(title)}</text>', f'<path class="pcb" d="{"".join(path(e, 1) for e in c["edge"])}"/>', '<path class="shade" d="' + "".join(f"M{X(q[0])} {Y(q[1])}H{X(q[2])}V{Y(q[3])}H{X(q[0])}z" for r, b, *q in c["parts"] if b == face and r != "J101" and r not in named) + '"/>', '<path class="shade f" d="' + "".join(B.pad(p, X, Y, S) for n, p in B.pads[B.at["J101"]] if p[8] < 0 or p[8] == (self.last if face else 0)) + '"/>']; busy, over_, spots = [], [], []
        for n, _, R in groups:
            for r in R:
                q = part(r); x, y = (X(q[2]) + X(q[4])) / 2, (Y(q[3]) + Y(q[5])) / 2; a, b = max(S(q[4] - q[2]), 19) / 2, max(S(q[5] - q[3]), 19) / 2; busy.append([x - a, y - b, x + a, y + b]); out.append(f'<g class="part{"" if q[1] == face else " back"}" data-r="{r}"><rect class="body" x="{x - a:.1f}" y="{y - b:.1f}" width="{2 * a:.1f}" height="{2 * b:.1f}" rx="3"/></g>'); x = next((z for z in (x, x + a - 11, x - a + 11) if not any(abs(z - u) < 19 and abs(y - v) < 19 for u, v in spots)), x); spots.append((x, y)); over_.append(badge(x, y, n))
        q = part(source[0]); x, y = (X(q[2]) + X(q[4])) / 2, (Y(q[3]) + Y(q[5])) / 2; words, sub = source[1].split("|")[0], "|".join(source[1].split("|")[1:]); tw = max(width(words, 12.5, 600), width(sub, 11.5, 400)) + 18; fx = min(max(x - tw / 2, 4), w - 4 - tw); t = self.tone_(source[2]); busy.append([x - 8, y - 8, x + 8, y + 8]); flag = [fx, top - 38, fx + tw, top - 8] if not sub else [fx, top - 42, fx + tw, top - 6]
        out.append(f'<g class="net t-{t}"><path class="wayb s" d="M{x:.1f} {flag[3]:.1f}V{y:.1f}"/><path class="way s" d="M{x:.1f} {flag[3]:.1f}V{y:.1f}"/></g><g class="part" data-r="{source[0]}"><rect class="body" x="{x - max(S(q[4] - q[2]), 15) / 2:.1f}" y="{y - max(S(q[5] - q[3]), 15) / 2:.1f}" width="{max(S(q[4] - q[2]), 15):.1f}" height="{max(S(q[5] - q[3]), 15):.1f}" rx="3"/></g><g class="port t-{t}"><rect class="tag" x="{flag[0]:.1f}" y="{flag[1]:.1f}" width="{tw:.1f}" height="{flag[3] - flag[1]:.1f}" rx="5"/><text x="{fx + tw / 2:.1f}" y="{flag[1] + 15.5:.1f}" font-size="12.5" font-weight="600" text-anchor="middle">{escape(words)}</text><text class="low" x="{fx + tw / 2:.1f}" y="{flag[1] + 29:.1f}" font-size="11.5" text-anchor="middle">{escape(sub)}</text></g>')
        busy.append([x - 4, flag[3], x + 4, y])
        for (n, _, R), _ in zip(groups, groups):                                 # its number beside every chip
            for r in R:
                q = busy[[z for _, _, L in groups for z in L].index(r)]; l = width(r, 11, 600); x, y = (q[0] + q[2]) / 2, (q[1] + q[3]) / 2; U = ([q[2] + 3, y - 6, q[2] + 3 + l, y + 6], [x - l / 2, q[1] - 14, x + l / 2, q[1] - 2], [x - l / 2, q[3] + 2, x + l / 2, q[3] + 14], [q[0] - 3 - l, y - 6, q[0] - 3, y + 6], [q[0] - 3, q[3] + 2, q[0] - 3 + l, q[3] + 14], [q[2] - l, q[3] + 2, q[2], q[3] + 14], [q[2] - l, q[1] - 14, q[2], q[1] - 2]); Q = next((z for z in ((U[at[r]],) if r in (at or {}) else ()) + U if z[0] > 12 and z[2] < w - 12 and not any(z[0] < v[2] and z[2] > v[0] and z[1] < v[3] and z[3] > v[1] for v in busy)), None)
                if Q is None:
                    self.bad = getattr(self, "bad", 0) + 1; Q = [q[2] + 3, y - 6, q[2] + 3 + l, y + 6]
                busy.append(Q); over_.append(f'<g class="part over" data-r="{r}"><text class="on tagged" x="{(Q[0] + Q[2]) / 2:.1f}" y="{Q[3] - 2:.1f}" font-size="11" font-weight="600" text-anchor="middle">{r}</text></g>')
        q = busy[len(named) - 1]; l = width(source[0], 11, 600); over_.append(f'<g class="part over" data-r="{source[0]}"><text class="on tagged" x="{(q[0] + q[2]) / 2:.1f}" y="{q[3] + 12:.1f}" font-size="11" font-weight="600" text-anchor="middle">{source[0]}</text></g>')
        h = Y(c["h"]) + 30
        if any(part(r)[1] != face for r in named):                               # what the broken outline means
            t = "стоит на лицевой стороне" if face else "стоит на обороте"; x = w - 22 - width(t, 12, 400); out.append(f'<g class="part back"><rect class="body" x="{x - 26:.1f}" y="{h - 9:.1f}" width="19" height="17" rx="3"/></g><text class="lg" x="{x:.1f}" y="{h + 4.2:.1f}" font-size="12">{t}</text>')
        for n, words, R in groups:
            over_.append(badge(22, h, n) + f'<text class="role" x="38" y="{h + 4.6:.1f}" font-size="13.5" font-weight="600">{escape(words)}</text><text class="code" x="38" y="{h + 21:.1f}" font-size="12">{", ".join(f'<tspan class="part" data-r="{r}">{r}</tspan>' for r in R)}</text>'); h += 44
        return f'<svg class="brd plan whole" viewBox="0 0 {w} {h - 8:.0f}" data-face="{face}" role="img" aria-label="Плата">{"".join(out + over_)}</svg>'

    @staticmethod
    def tone_(n):
        return Sheet.tone(n)

    @staticmethod
    def name(r, body, spot, pads, X, Y):
        """the number of a part on its body: between the pads if there is room"""
        x0, y0, x1, y1 = fx0, fy0, fx1, fy1 = body; mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        for p in pads:
            a = [X(p[2] - p[4] / 2), Y(p[3] - p[5] / 2), X(p[2] + p[4] / 2), Y(p[3] + p[5] / 2)]
            if a[0] < mx < a[2] and a[1] < my < a[3]:
                continue
            if abs((a[0] + a[2]) / 2 - mx) / (x1 - x0) > abs((a[1] + a[3]) / 2 - my) / (y1 - y0):
                fx0, fx1 = (max(fx0, a[2]), fx1) if a[2] < mx else (fx0, min(fx1, a[0]))
            else:
                fy0, fy1 = (max(fy0, a[3]), fy1) if a[3] < my else (fy0, min(fy1, a[1]))
        flat = spot[2] - spot[0] >= spot[3] - spot[1]
        for b, most, up in (((fx0, fy0, fx1, fy1), 13.5, 0), *[(spot, 12, 0)] * flat, ((fx0, fy0, fx1, fy1), 13.5, 1), (spot, 12, int(not flat))):
            a, z = (b[2] - b[0], b[3] - b[1]) if not up else (b[3] - b[1], b[2] - b[0]); s = min(most, z * .8, (a - 3) / width(r, 1))
            if s >= 8.6:
                mx, my = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2; spin = f' transform="rotate(-90 {mx:.1f} {my:.1f})"' if up else ""
                return f'<g class="part over" data-r="{r}"><text class="on" x="{mx:.1f}" y="{my:.1f}" font-size="{s:.1f}" font-weight="600" text-anchor="middle" dominant-baseline="central"{spin}>{r}</text></g>'
        return ""


def spread(Q, a, b):
    """Q: [(where it wants its middle, width)] from left to right -> the middles, side by side between a and b, each as near to its place as it can be"""
    done = []
    for i, (x, tw) in enumerate(Q):
        done.append([x, tw, [i]])
        while len(done) > 1 and done[-2][0] + done[-2][1] / 2 > done[-1][0] - done[-1][1] / 2:
            z, y = done.pop(), done.pop(); I = y[2] + z[2]; s, want = 0, []
            for j in I:
                want.append(Q[j][0] - s - Q[j][1] / 2); s += Q[j][1]
            done.append([sum(want) / len(want) + s / 2, s, I])
    out = []
    for m, tw, I in done:
        s = min(max(m - tw / 2, a), b - tw)
        for j in I:
            out.append(s + Q[j][1] / 2); s += Q[j][1]
    for i in range(1, len(out)):
        out[i] = max(out[i], out[i - 1] + (Q[i - 1][1] + Q[i][1]) / 2)
    return out


def stairs(Q):
    """Q: [(place, middle of its words)] from left to right -> in which lane each line goes aside, so that none crosses another"""
    out = [0] * len(Q)
    for sg in (1, -1):
        chain, last = 0, None
        for i in range(len(Q)) if sg > 0 else range(len(Q) - 1, -1, -1):
            x, m = Q[i]
            if (x - m) * sg > 2:
                chain = chain + 1 if last is not None and (last - m) * sg > -9 else 0; out[i] = chain; last = x
            else:
                chain, last = 0, None
    return out


def lead2(R, b):
    """from a tag to its point"""
    x, y = b[0], b[1]; return ((min(max(x, R[0] + 6), R[2] - 6), R[3] if y > R[3] else R[1]) if R[0] + 2 < x < R[2] - 2 else (R[0] if x <= R[0] + 2 else R[2], min(max(y, R[1] + 6), R[3] - 6))), (x, y)


def sheet_nets(refs, B):
    return {n for r in refs for n, _ in B.pads[B.at[r]]}
