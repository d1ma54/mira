"""Where the parts of a page stand on the card. One side of the card, the parts of the page in full light, the way of the current over them as one line, and the words
in columns beside them. What stands on the other side, and the thin lines between the parts, are there too, but show only when the mouse asks for them."""
import collections
import math
import os
import re
import sys
from html import escape

import numpy as np

import lead
import maze
from draw import Sheet, width
from face import CODE, ROLE, arrow, badge, code, span
from plan import FINGERS, HUES, Field, Plan, lead2, settle, spread, stairs

TITLE, ROW, GAP = 30, 19, 26                                                     # the line above the picture, the legend below it, one row below it, from the parts to the words
SIDE = ("лицевая сторона", "обратная сторона")


def columns(items, parts, box, w, y0, y1, fixed=0, rows="tb", seed=1, rim=(), GAP=GAP, want=()):
    """words left and right of the parts in columns, above and below them in rows. items: [(width, height, [boxes])], parts: every box, box: all they take together.
    fixed: the parts must not move up or down. rim: the edge of the card, pieces (x0, y0, x1, y1). -> cost, [(x, y, side)], (dx, dy): how far the board moves"""
    n = len(items); A = [[sum((b[0] + b[2]) / 2 for b in B) / len(B), sum((b[1] + b[3]) / 2 for b in B) / len(B)] for _, _, B in items]; sides = "lr" + rows; reach = []
    for iw, ih, B in items:
        own = {tuple(b) for b in B}; oth = [p for p in parts if tuple(p) not in own]; R = {}
        for s in sides:
            best = 1e9
            for b in B:
                lev = s in "lr"; lo, hi = (b[1], b[3]) if lev else (b[0], b[2])
                for v, e in ((.5 * (lo + hi), 0), (lo + 3, 1), (hi - 3, 1), (lo - 6, 14), (hi + 6, 14)):
                    a, z = {"l": (box[0], b[0]), "r": (b[2], box[2]), "t": (box[1], b[1]), "b": (b[3], box[3])}[s]; c = 0
                    for p in oth:
                        q = p if lev else (p[1], p[0], p[3], p[2])
                        if q[1] - 2 < v < q[3] + 2:
                            c += max(0, min(z, q[2]) - max(a, q[0]))
                    best = min(best, z - a + 3 * c + e)
            R[s] = best + (0 if s in "lr" else 16)
        reach.append({s: v + (0 if len(reach) >= len(want) or want[len(reach)] in (None, s) else 4000) for s, v in R.items()})

    def place(S):
        z = sum(reach[i][S[i]] for i in range(n)); I = {s: sorted((i for i in range(n) if S[i] == s), key=lambda i: A[i][s in "lr"]) for s in sides}; wl, wr = (max((items[i][0] for i in I[s]), default=-GAP) for s in "lr"); tall = lambda s: max((items[i][1] for i in I.get(s, ())), default=-10)
        need = wl + wr + 2 * GAP + box[2] - box[0]; z += 60 * max(0, need - w + 12); dx = (w - need) / 2 + wl + GAP - box[0]; ht, hb = tall("t") + 10, tall("b") + 10; hh = box[3] - box[1] + ht + hb
        if fixed:
            dy = 0; z += 60 * max(0, y0 + ht - box[1]) + 60 * max(0, box[3] + hb - y1)
        else:
            z += 60 * max(0, hh - (y1 - y0)); dy = (y1 + y0 - hh) / 2 + ht - box[1]
        out = [None] * n
        for s in "lr":
            if I[s]:
                H = [items[i][1] + 9 for i in I[s]]; z += 60 * max(0, sum(H) - (y1 - y0)); M = spread([(A[i][1] + dy, h) for i, h in zip(I[s], H)], y0, y1)
                for i, m in zip(I[s], M):
                    d = abs(m - A[i][1] - dy); z += d + .01 * d * d; out[i] = (box[0] + dx - GAP - items[i][0] if s == "l" else box[2] + dx + GAP, m - items[i][1] / 2, s)
        for s in rows:
            if I[s]:
                W = [items[i][0] + 14 for i in I[s]]; a, b = box[0] + dx - GAP + 8, box[2] + dx + GAP - 8; z += 60 * max(0, sum(W) - (b - a)); M = spread([(A[i][0] + dx, v) for i, v in zip(I[s], W)], a, b)
                for i, m in zip(I[s], M):
                    d = abs(m - A[i][0] - dx); z += d + .01 * d * d; out[i] = (m - items[i][0] / 2, box[1] + dy - 10 - items[i][1] if s == "t" else box[3] + dy + 10, s)
        for (x, y, _), (iw, ih, _) in zip(out, items):
            z += 90 * sum(a + dx < x + iw and c + dx > x and b + dy < y + ih and d + dy > y for a, b, c, d in rim)
        return z + .04 * abs(sum(items[i][1] for i in I["l"]) - sum(items[i][1] for i in I["r"])), out, (dx, dy)
    rnd = np.random.default_rng(seed); best = None
    for turn in range(9):
        S = [min(reach[i], key=reach[i].get) for i in range(n)] if turn == 0 else [sides[int(rnd.integers(0, len(sides)))] for _ in range(n)]; got = place(S); more = True
        while more:
            more = False
            for i in rnd.permutation(n):
                for s in sides:
                    if s != S[i]:
                        T = S[:]; T[i] = s; q = place(T)
                        if q[0] < got[0] - .01:
                            S, got, more = T, q, True
            for i in range(n):
                for j in range(i):
                    if S[i] != S[j]:
                        T = S[:]; T[i], T[j] = T[j], T[i]; q = place(T)
                        if q[0] < got[0] - .01:
                            S, got, more = T, q, True
        if best is None or got[0] < best[0]:
            best = got
    return best


class Where(Plan):
    def picture(self, key, sheet, face, say, title="", num=None, way=(), marks=(), near=(), hide="", cols=1, rows="tb", ports=0, skip=(), flags=(), beside=None, put=None, foot=1, top=30, w=744, h=494, pad=.6, room=(0, 0, 0, 0), field=(), far=.22, quietly=1, still=(), legend=None, more=(), back=None, calm=0, sky=0, side=None, gap=GAP):
        """sheet: the drawing of the page, face: the side of the card. say: {parts: what they do}. title: the line above the picture. marks: [((x mm, y mm) or "U201.4", words, net, number, 1 in / -1 out, small words)]: where the current comes from and goes to.
        way: [(net, [(x mm, y mm), ...]) or ("U404.6", "U405.1")]. near: parts of the card that only help to find the place. hide: parts of the page that show only when they are asked for. cols: words in columns, else each beside its part. ports: the flags of the sheet stand at their pins. still: nets whose way has no arrows.
        legend: {colour: what it is on this page}. back: {part on the other side: what it does}. calm: the lines between the parts are seen without the mouse. sky: so many points of free place above the upper edge of the card. side: {parts: "l" "r" "t" "b"}: on which side their words stand. gap: from the parts to the columns of words. more: [(where, parts, what they do)]: parts of the page that stand outside this window or have no room for words. beside: {parts: what they do}: they stand here but are not on the way: pale, their words in the line below"""
        c, B, num = self.c, self.b, num or {}; part = lambda r: c["parts"][B.at[r]]; mine = [r for r in sheet.refs if r != "J101"]; refs = [r for r in mine if part(r)[1] == face and r not in hide.split() and (r[:2] != "TP" or r in hide.split("+"))]; quiet = [r for r in mine if r not in refs]; other = [r for r in mine if part(r)[1] != face and r[:2] != "TP"]; self.tone = sheet.tone; self.legend = legend or {}; self.back = back or {}; self.calm = calm; self.sky = sky; self.put = put or {}; self.side = side or {}; self.gap = gap; self.loud = {r for _, L, _ in more for r in L.split()}; self.beside = beside or {}; self.pale = {r for q in self.beside for r in q.split()}
        self.laid = [not isinstance(q[1], list) for q in way]; self.deep = [isinstance(q[0], str) and q[0][0] == "~" or q[0] == "GND" for q in way]; way = [(q[0].lstrip("~"), q[1]) if isinstance(q[1], list) else B.track(*q) for q in way]; at = lambda q: next(p[2:4] for _, p in B.pads[B.at[q.rsplit(".", 1)[0]]] if str(p[1]) == q.rsplit(".", 1)[1]); marks = [(tuple(v / 100 for v in at(m[0])) if isinstance(m[0], str) else m[0], *m[1:]) for m in marks]
        for q in [*say, *self.beside]:
            assert all(r in refs for r in q.split()), (key, q, "not on this side or hidden")
        tags = [(m[0], m[1], m[2], m[3] if len(m) > 3 else None, m[5] if len(m) > 5 else "", len(m) < 6, m[4]) for m in marks]; have = {m[2] for m in marks}; seen = set()      # (point or points, words, net, number, small words, large, 1 in or -1 out)
        for q in sheet.ports if ports else ():
            words, net, sub, way_in = q; pads = [(r, p) for r in refs for n, p in B.pads[B.at[r]] if n == net and f"{r}.{p[1]}" in sheet.pin]
            if net in have or (words, net) in seen or words in skip or net in skip or not pads:
                continue
            seen.add((words, net)); tags.append(([self.tip(r, p) for r, p in pads], words, net, None, sub, False, 1 if way_in else -1))
        for pins, words, sub in flags:
            L = [(q.rsplit(".", 1)[0], next((n, p) for n, p in B.pads[B.at[q.rsplit(".", 1)[0]]] if str(p[1]) == q.rsplit(".", 1)[1])) for q in pins.split()]; tags.append(([self.tip(r, p) for r, (_, p) in L], words.lstrip("<>"), L[0][1][0], None, sub, False, {"<": 1, ">": -1}[words[0]]))
        pts = [q for r in refs for q in ((part(r)[2] / 100, part(r)[3] / 100), (part(r)[4] / 100, part(r)[5] / 100))] + [q for _, P in way for q in P] + [t[0] for t in tags if not isinstance(t[0], list)]
        box = [min(x for x, _ in pts) - pad - room[0], min(y for _, y in pts) - pad - room[1], max(x for x, _ in pts) + pad + room[2], max(y for _, y in pts) + pad + room[3]]; slot = [t for t in tags if foot and not isinstance(t[0], list) and t[0][1] > FINGERS]
        under = 22 + max([(18 if t[5] else 16) * len(t[1].split("|")) + 9 + 13 * len(t[4].split("|") if t[4] else []) for t in slot], default=-22)
        if slot:
            box[3] = c["h"] / 100
        self.low = self.rows(other, more, [r for r in mine if r[:2] == "TP" and r not in refs], w); LOW = self.LOW = max(50, 23 + ROW * len(self.low) + 2); y0, y1 = TITLE + 6, h - LOW - 6; best, cost = None, 1e12; self.thin = [P for n in sheet.nets if sheet.tone(n) in ("sig", "sigb", "sigc", "sw") and n != "GND" and not n.startswith("unconnected-") for P in self.tree(n, refs, sheet.pin)] if calm else []
        self.br = self.branches(way, [r for r in refs if r not in self.pale], sheet, face)
        for step in range(36):                                                   # as large as it can be
            k = top * .955 ** step; got = self.lay(box, k, w, y0, y1, refs, near, say, num, way, tags, slot, under, far, cols, rows)
            if not got:
                continue
            z = got[0] + len(got[1]["who"]) * 7 * step
            if os.environ.get("TALK"):
                print(key, step, f"k {k:.1f} cost {got[0]:.0f} with the size {z:.0f}", file=sys.stderr)
            if z < cost:
                best, cost = got, z
            if cost < len(got[1]["who"]) * 7 * (step + 1):
                break
        assert best, (key, "the words find no place")
        self.bad = best[1]["bad"]; lines = {n: self.tree(n, refs if calm else refs + quiet, sheet.pin) for n in sheet.nets if sheet.tone(n) in ("sig", "sigb", "sigc", "sw") and n != "GND" and not n.startswith("unconnected-")} if quietly else {}
        self.hint = bool(any(lines.values())) and not way and not calm
        return self.paint(key, face, w, h, sheet, title, refs, quiet, other, near, say, num, way, tags, field, lines, still, **best[1])

    def rows(self, other, more, probes, w):
        """the lines below the picture: the parts of the page that have no words on it -> [[(x, kind, words)]]"""
        L = [("Рядом:", [(q.split(), s) for q, s in self.beside.items()]), ("На другой стороне:", [([r], self.back.get(r, "")) for r in other]), *((a + ":", [(b.split(), c)]) for a, b, c in more), ("Место для измерения:", [(probes, "")] if probes else [])]; out, x, lim = [[]], 14, w - 116 - 20
        for head, G in L:
            for k, (refs, words) in enumerate(G):
                q = [("lg", head, width(head, 12, 400) + 8)] * (k == 0) + [("chip", r, width(r, 12, 600) + 12 + (5 if words else 6)) for r in refs] + ([("wd", words, width(words, 12, 400) + 14)] if words else [])
                if out[-1] and x + sum(z for *_, z in q) - 14 > lim:
                    out.append([]); x = 14
                for kind, s, z in q:
                    out[-1].append((x, kind, s)); x += z
                if x - 14 > lim:
                    print([*refs], "the line below the picture is too long:", round(x - 14 - lim), file=sys.stderr)
        return [q for q in out if q]

    def ways(self, way, pt):
        """the ways of the page on the screen; the ones that follow a track lose its small steps"""
        return [(n, lead.square([pt(*q) for q in P], getattr(self, "jog", 15)) if laid else [pt(*q) for q in P]) for (n, P), laid in zip(way, self.laid)]

    @staticmethod
    def ends(ways, tags, who, where, pt):
        """a way whose flag stands beside its end turns into the flag"""
        out = [(n, list(P)) for n, P in ways]
        for (kind, q), w in zip(who, where):
            if kind == "tag" and len(w) > 3 and w[3]:
                p = pt(*tags[q][0]); _, P, e = min(((math.dist(P[e], p), P, e) for _, P in out for e in (0, -1)), key=lambda z: z[0]); new = (P[e][0] + 15 * w[3][0], P[e][1] + 15 * w[3][1]); P.insert(0 if e == 0 else len(P), new)
        return out

    @staticmethod
    def join(ways, tags, lanes, pt, tops):
        """a way that ends on a contact of the slot runs on, past the edge of the card, to its words: one line -> the ways, the flags that need no line of their own"""
        ways = [(n, [list(p) for p in P]) for n, P in ways]; done = set()
        for q, (m, ly) in lanes.items():
            e = pt(*tags[q][0]); best = None
            for n, P in ways:
                for end in (0, -1):
                    if n == tags[q][2] and abs(P[end][0] - e[0]) < 14 and abs(P[end][1] - e[1]) < 60:
                        d = math.dist(P[end], e); best = min(best or (1e9,), (d, n, end, P), key=lambda z: z[0])
            if not best:
                continue
            _, n, end, P = best; P = P if end else P[::-1]; i = len(P) - 1
            while i and abs(P[i - 1][0] - P[-1][0]) < 2:                          # its last upright piece moves to the middle of the contact
                i -= 1
            for p in P[i:]:
                p[0] = e[0]
            if i == len(P) - 1:
                P.append([e[0], e[1]])
            y = tops[q]; P += [[e[0], y]] if abs(m - e[0]) < 2.5 else [[e[0], ly], [m, ly], [m, y]]; L = []
            for p in P:                                                          # no point in the middle of a straight piece
                while len(L) > 1 and (abs(L[-2][0] - L[-1][0]) < .1 and abs(L[-1][0] - p[0]) < .1 or abs(L[-2][1] - L[-1][1]) < .1 and abs(L[-1][1] - p[1]) < .1):
                    L.pop()
                L.append(p)
            best[3][:] = L if end else L[::-1]; done.add(q)
        return ways, done

    def branches(self, way, refs, sheet, face):
        """from the way of the current to the pads beside it: straight pieces of its own copper, each pad by the shortest one -> [(net, [(x mm, y mm), ...])]"""
        c, B, lay_, out = self.c, self.b, self.last if face else 0, []
        for n in dict.fromkeys(n for n, _ in way):
            if n == "GND":
                continue
            m = B.net(n); W = [list(P) for q, P in way if q == n]; pads = [(r, p) for r in refs for q, p in B.pads[B.at[r]] if q == n and f"{r}.{p[1]}" in sheet.pin and (p[8] < 0 or p[8] == lay_)]
            rings = [[np.array(r, float).reshape(-1, 2) / 100 for r in R] for l, *R in c["areas"].get(m, []) if l == lay_]; lines = [(q[1] / 200, np.array(q[-1], float).reshape(-1, 2) / 100) for q in c["tracks"].get(m, []) if q[0] == lay_]; spots = [(p[2] / 100, p[3] / 100, p[4] / 200, p[5] / 200) for q, p in ((q, p) for i in B.at.values() for q, p in B.pads[i] if q == n)]

            def copper(P):
                """how much of this line lies on the copper of the net"""
                Q = np.array([(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for a, b in zip(P, P[1:]) for t in np.linspace(0, 1, max(2, int(math.dist(a, b) / .15)))]); ok = np.zeros(len(Q), bool)
                for G in rings:
                    odd = np.zeros(len(Q), bool)
                    for r in G:
                        a, b = r, np.roll(r, -1, 0)
                        for i, (x, y) in enumerate(Q):
                            if not ok[i]:
                                up = (a[:, 1] > y) != (b[:, 1] > y); dy = b[:, 1] - a[:, 1]; odd[i] ^= bool(np.count_nonzero(up & (x < (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / np.where(dy == 0, 1, dy) + a[:, 0])) % 2)
                    ok |= odd
                for hw, L in lines:
                    for a, b in zip(L, L[1:]):
                        d = b - a; t = np.clip(((Q - a) @ d) / max(d @ d, 1e-9), 0, 1); ok |= np.hypot(*(Q - a - t[:, None] * d).T) < hw + .05
                for x, y, hx, hy in spots:
                    ok |= (abs(Q[:, 0] - x) < hx + .05) & (abs(Q[:, 1] - y) < hy + .05)
                return ok.mean()
            crosses = lambda P, p: any(min(a[0], b[0]) < (p[2] + p[4] / 2) / 100 and max(a[0], b[0]) > (p[2] - p[4] / 2) / 100 and min(a[1], b[1]) < (p[3] + p[5] / 2) / 100 and max(a[1], b[1]) > (p[3] - p[5] / 2) / 100 for a, b in zip(P, P[1:]))
            left = [(r, p) for r, p in pads if not any(crosses(P, p) for P in W)]
            while left:
                best = None
                for r, p in left:
                    x, y = p[2] / 100, p[3] / 100
                    for P in W:
                        for (x0, y0), (x1, y1) in zip(P, P[1:]):
                            u, v = min(max(x, min(x0, x1)), max(x0, x1)), min(max(y, min(y0, y1)), max(y0, y1))
                            for C in ([(u, v), (x, y)],) if u == x or v == y else ([(u, v), (u, y), (x, y)], [(u, v), (x, v), (x, y)]):
                                z = sum(math.dist(a, b) for a, b in zip(C, C[1:])) + 1.5 * (len(C) - 2)
                                if .2 < z < (best[0] if best else 30) and copper(C) > .93:
                                    best = (z, C, r, p)
                if not best:
                    break
                out.append((n, best[1])); W.append(best[1]); left = [(r, p) for r, p in left if not crosses(best[1], p)]
            if left and os.environ.get("TALK"):
                print("no straight copper to", *(f"{r}.{p[1]}" for r, p in left), file=sys.stderr)
        return out

    def spots(self, R, pt):
        """every part with its pads, on the screen"""
        c, B, out = self.c, self.b, {}
        for r in R:
            i = B.at[r]; P = [p for _, p in B.pads[i]]; q = c["parts"][i]; a, b = pt(q[2] / 100, q[3] / 100), pt(q[4] / 100, q[5] / 100)
            out[r] = [min([a[0]] + [pt((p[2] - p[4] / 2) / 100, 0)[0] for p in P]), min([a[1]] + [pt(0, (p[3] - p[5] / 2) / 100)[1] for p in P]), max([b[0]] + [pt((p[2] + p[4] / 2) / 100, 0)[0] for p in P]), max([b[1]] + [pt(0, (p[3] + p[5] / 2) / 100)[1] for p in P])]
        return out

    @staticmethod
    def size(tag):
        """the width and the height of a flag"""
        _, words, _, nr, sub, big, _ = tag; t = words.split("|"); sb = sub.split("|") if sub else []; return max([width(z, 14 if big else 12.5) for z in t] + [width(z, 11.5, 400) for z in sb]) + 18, (18 if big else 16) * len(t) + 9 + 13 * len(sb)

    @classmethod
    def flag(cls, tag, place, item):
        """the rectangle of a flag: its place without the number of the step"""
        a, b = cls.size(tag); x, y, s = place[:3]; iw, ih, _ = item; bx, by = (x, y) if s == "end" else (x + (iw - a) / 2, y if s == "slot" else y + ih - b) if s in ("slot", "sky") else (x + iw - a, y + ih - b); return (bx, by, bx + a, by + b)
        _, words, _, nr, sub, big, _ = tag; x, y, s = place; iw, ih, _ = item; t = words.split("|"); sb = sub.split("|") if sub else []; tw = max([width(z, 14 if big else 12.5) for z in t] + [width(z, 11.5, 400) for z in sb]) + 18; th = (18 if big else 16) * len(t) + 9 + 13 * len(sb); bx = x if s == "r" else x + iw - tw if s == "l" else x + (iw - tw) / 2 + (12 if nr else 0); bx += 24 if nr and s == "r" else 0; bx -= 24 if nr and s == "l" else 0
        return (bx, y, bx + tw, y + th)

    def team(self, L, spot, refs):
        """the frame round parts that do one work, when nothing else stands among them"""
        if len(L) < 2:
            return None
        size = sum((spot[r][2] - spot[r][0]) * (spot[r][3] - spot[r][1]) for r in L)
        for m in (5, 3.5, 2):                                                    # a neighbour close by makes the frame tighter
            b = [f(spot[r][i] for r in L) + d for i, (f, d) in enumerate(((min, -m), (min, -m), (max, m), (max, m)))]
            if (b[2] - b[0]) * (b[3] - b[1]) < 4.5 * size and not any(r not in L and spot[r][0] < b[2] and spot[r][2] > b[0] and spot[r][1] < b[3] and spot[r][3] > b[1] for r in refs):
                return b
        return None

    def solid(self, r, pt):
        """the body of a part and its pads, on the screen"""
        i = self.b.at[r]; q = self.c["parts"][i]; R = [(*pt(q[2] / 100, q[3] / 100), *pt(q[4] / 100, q[5] / 100))]; return R + [(*pt((p[2] - p[4] / 2) / 100, (p[3] - p[5] / 2) / 100), *pt((p[2] + p[4] / 2) / 100, (p[3] + p[5] / 2) / 100)) for _, p in self.b.pads[i]]

    def signs(self, refs, W, pt):
        """parts with two ends that the way runs through carry their sign between the ends, as on the drawing -> {part: (kind, x, y, angle, length, rectangle)}"""
        out = {}; self.slim = {}
        for r in refs:
            kind = re.match("[A-Z]+", r)[0]; P = collections.defaultdict(list)
            for _, p in self.b.pads[self.b.at[r]]:
                P[str(p[1])].append(p)
            if kind not in ("L", "R", "D", "F", "C") or len(P) != 2:
                continue
            A, E = ([min(pt(p[2] / 100, 0)[0] - p[4] / 200 * self.k for p in Q), min(pt(0, p[3] / 100)[1] - p[5] / 200 * self.k for p in Q), max(pt(p[2] / 100, 0)[0] + p[4] / 200 * self.k for p in Q), max(pt(0, p[3] / 100)[1] + p[5] / 200 * self.k for p in Q)] for Q in (P[k] for k in sorted(P))); lev = abs(A[0] + A[2] - E[0] - E[2]) > abs(A[1] + A[3] - E[1] - E[3]); i = 0 if lev else 1
            lo, hi = sorted(([A[i], A[i + 2]], [E[i], E[i + 2]])); g0, g1 = lo[1], hi[0]; mid = (g0 + g1) / 2; side = (max(A[1 - i], E[1 - i]) - 2, min(A[3 - i], E[3 - i]) + 2)
            on = [s[1 - i] for _, L in W for s, e in zip(L, L[1:]) if abs(s[1 - i] - e[1 - i]) < .6 and min(s[i], e[i]) - 5 <= mid <= max(s[i], e[i]) + 5 and side[0] < s[1 - i] < side[1]]
            if not on or g1 - g0 < 17 or side[1] - side[0] < (13 if kind != "D" or getattr(self, "old", 1) else 9):
                if on and g1 - g0 > 3:
                    self.slim[r] = [g0, on[0] - 9, g1, on[0] + 9] if lev else [on[0] - 9, g0, on[0] + 9, g1]
                continue
            l = g1 - g0; c = on[0]; first_low = (A[i] < E[i]); turn = (0 if not first_low else 180) if lev else (90 if not first_low else 270)     # a diode points to its first end, the cathode
            x, y = (mid, c) if lev else (c, mid); b = 9; out[r] = (kind, x, y, turn, l, [g0, c - b, g1, c + b] if lev else [c - b, g0, c + b, g1])
        return out

    @staticmethod
    def sign(kind, x, y, turn, l, box):
        """the drawing of one sign: it covers the way between the two ends"""
        s = min(1, (min(l, 62) - 4) / 30); h = l / 2
        if kind == "L":
            q = 7.5 * s; d = f"M{-h:.1f} 0H{-2 * q:.1f}" + f"a{q / 2:.1f} {q * .62:.1f} 0 0 1 {q:.1f} 0" * 4 + f"H{h:.1f}"
        elif kind == "C":
            d = f"M{-h:.1f} 0H{-2.6:.1f}M{2.6:.1f} 0H{h:.1f}M-2.6 {-8 * s:.1f}V{8 * s:.1f}M2.6 {-8 * s:.1f}V{8 * s:.1f}"
        elif kind == "D":
            d = f"M{-h:.1f} 0H{h:.1f}"; d += f"M{-5.5 * s:.1f} {-6.5 * s:.1f}V{6.5 * s:.1f}L{5.5 * s:.1f} 0zM{5.5 * s:.1f} {-6.5 * s:.1f}V{6.5 * s:.1f}"
        else:
            a = 11 * s; d = f"M{-h:.1f} 0H{-a:.1f}M{a:.1f} 0H{h:.1f}M{-a:.1f} {-4.6 * s:.1f}H{a:.1f}V{4.6 * s:.1f}H{-a:.1f}z" + (f"M{-a:.1f} 0H{a:.1f}" if kind == "F" else "")
        return f'<rect class="symb" x="{box[0]:.1f}" y="{box[1]:.1f}" width="{box[2] - box[0]:.1f}" height="{box[3] - box[1]:.1f}"/><path class="sym{" full" if kind == "D" else ""}" transform="translate({x:.1f} {y:.1f}) rotate({turn})" d="{d}"/>'

    def inner(self, r, item, W, pt):
        """a large part carries its words itself, below its number -> their place or None"""
        b, *pads = self.solid(r, pt); iw, ih, _ = item; x, m = (b[0] + b[2]) / 2 - iw / 2, (b[1] + b[3]) / 2; hit = lambda q, R, d: q[0] - d < R[2] and q[2] + d > R[0] and q[1] - d < R[3] and q[3] + d > R[1]
        for y in (m + 8, max([q[3] for q in pads if q[1] < m + 8] or [m]) + 4, min([q[1] for q in pads] or [m]) - ih - 4):
            R = (x - 3, y, x + iw + 3, y + ih)
            if not (R[0] < b[0] + 3 or R[2] > b[2] - 3 or R[1] < b[1] + 3 or R[3] > b[3] - 3 or any(hit(q, R, 2) for q in pads) or R[1] < m < R[3] or any(hit((min(a[0], e[0]), min(a[1], e[1]), max(a[0], e[0]), max(a[1], e[1])), R, 4) for _, P in W for a, e in zip(P, P[1:]))):
                return (x, y, "in")
        return None

    def lay(self, box, k, w, y0, y1, refs, near, say, num, way, tags, slot, under, far, cols, rows):
        """one size: where the board stands and where the words go"""
        c = self.c; cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2; my = (y0 + y1) / 2; H = c["h"] / 100
        if (box[3] - box[1]) * k > y1 - y0 - under + 4 or (box[2] - box[0]) * k > w - 12:
            return None
        if slot:
            cy = H - (y1 - under - my) / k
        else:                                                                    # no empty place above the card or below it
            a, b = my - cy * k, my + (H - cy) * k
            if b - a < y1 - y0:
                cy = H / 2
            elif a > y0 + 4:
                cy += (a - y0 - 4) / k
            elif b < y1 - 4:
                cy -= (y1 - 4 - b) / k
        if self.sky:                                                             # the flag above the card needs its place
            cy = min(cy, (my - y0 - self.sky) / k)
            if my + (box[3] - cy) * k > y1 + 4:
                return None
        pt = lambda x, y: (w / 2 + (x - cx) * k, my + (y - cy) * k); spot = self.spots(refs, pt); W = self.ways(way, pt); items, who = [], []
        for q, words in say.items():
            t = words.split("|"); iw = max([width(z, ROLE) + (22 if i == 0 and q.split()[0] in num else 0) for i, z in enumerate(t)] + [width(self.tag(q), CODE, 400)]); items.append((iw + 2, 16 * len(t) + 16, [spot[r] for r in q.split()])); who.append(("say", q))
        for i, (p, words, net, nr, sub, big, _) in enumerate(tags):
            iw, ih = self.size(tags[i]); e = 9 if nr else 0; P = p if isinstance(p, list) else [p]; items.append((iw + e, ih + e, [[*pt(*q), *pt(*q)] for q in P])); who.append(("tag", i))
        small = [r for r in refs if r[:2] != "TP" and not any(r in q.split() for q in say) and not self.fits(r, spot[r])]; lanes, where = {}, [None] * len(items)
        for j, (kind, q) in enumerate(who):
            if kind == "say" and " " not in q:
                where[j] = self.inner(q, items[j], W, pt)
        if slot:
            bottom = pt(0, H)[1]; Q = sorted((tags[q][0][0], j) for j, (kind, q) in enumerate(who) if kind == "tag" and tags[q] in slot); mid = spread([(pt(x, 0)[0], items[j][0] + 8) for x, j in Q], 4, w - 4)
            for (x, j), m, n in zip(Q, mid, stairs([(pt(x, 0)[0], m) for (x, _), m in zip(Q, mid)])):
                where[j] = (m - items[j][0] / 2, bottom + 20, "slot"); lanes[who[j][1]] = (m, bottom + 5 + 6 * n)
        if self.sky:
            for j, (kind, q) in enumerate(who):
                if kind == "tag" and not isinstance(tags[q][0], list) and tags[q][0][1] < 1.3:
                    x = pt(tags[q][0][0], 0)[0]; where[j] = (x - items[j][0] / 2, pt(0, 0)[1] - 9 - items[j][1], "sky")
        if not cols:                                                             # a flag at the end of its way: the way runs straight into it
            lost = 0; busy = list(spot.values()) + [[q[0] - 2, q[1] - 2, q[0] + items[j][0] + 2, q[1] + items[j][1] + 2] for j, q in enumerate(where) if q]
            for j, (kind, q) in enumerate(who):
                if kind != "tag" or where[j] or isinstance(tags[q][0], list):
                    continue
                p = pt(*tags[q][0]); tw, th = self.size(tags[q]); ends = [(a, b) for _, P in W for a, b in ((P[0], P[1]), (P[-1], P[-2])) if math.dist(a, p) < 7]
                if not ends:
                    continue
                a, b = ends[0]; u, v = (1 if a[0] > b[0] else -1, 0) if abs(a[0] - b[0]) >= abs(a[1] - b[1]) else (0, 1 if a[1] > b[1] else -1); best = None
                for (x, y), c_ in (((u, v), 0), ((v, u), 30), ((-v, -u), 30)):
                    for m in (0, -.3, .3):
                        e_ = 14 if c_ else 0; R = (a[0] + (x * (tw / 2 + e_) if x else m * tw) - tw / 2, a[1] + (y * (th / 2 + e_) if y else m * th) - th / 2); R = (*R, R[0] + tw, R[1] + th); z = c_ + 40 * abs(m) + sum(200 for o in busy if o[0] - 3 < R[2] and o[2] + 3 > R[0] and o[1] - 3 < R[3] and o[3] + 3 > R[1]) + sum(200 for _, P in W for s, e in zip(P, P[1:]) if (s, e) not in ((a, b), (b, a)) and min(s[0], e[0]) - 6 < R[2] and max(s[0], e[0]) + 6 > R[0] and min(s[1], e[1]) - 6 < R[3] and max(s[1], e[1]) + 6 > R[1]) + 40 * (max(0, 12 - R[0]) + max(0, R[2] - w + 12) + max(0, y0 + 4 - R[1]) + max(0, R[3] - y1))
                        if best is None or z < best[0]:
                            best = (z, R, (x, y) if c_ else None)
                if best[0] < 190:
                    where[j] = (best[1][0], best[1][1], "end", best[2]); busy.append(list(best[1]))
                else:
                    lost += 260
        I = [j for j in range(len(items)) if where[j] is None]
        if cols:
            L = I; B_ = [list(b) for b in spot.values()] + [[min(x for x, _ in P), min(y for _, y in P), max(x for x, _ in P), max(y for _, y in P)] for P in [P for _, P in W] + [[pt(*q) for q in P] for P in self.thin]]
            hull = [min(b[0] for b in B_), min(b[1] for b in B_), max(b[2] for b in B_), max(b[3] for b in B_)]; z, place, (dx, dy) = columns([items[j] for j in L], [list(b) for b in spot.values()], hull, w, y0, y1 - (under if slot else 0), fixed=bool(slot) or hull[3] - hull[1] > (y1 - y0) * .8 or cols == 2, rows=rows, GAP=self.gap, want=[self.side.get(who[j][1]) if who[j][0] == "say" else None for j in L], rim=[(min(a[0], b[0]) - 2, min(a[1], b[1]) - 2, max(a[0], b[0]) + 2, max(a[1], b[1]) + 2) for e in c["edge"] for a, b in ((pt(e[i] / 100, e[i + 1] / 100), pt(e[i + 2] / 100, e[i + 3] / 100)) for i in range(0, len(e) - 2, 2))]); cx -= dx / k; cy -= dy / k; items = [(a, b, [[q[0] + dx, q[1] + dy, q[2] + dx, q[3] + dy] for q in B]) for a, b, B in items]
            for j, q in zip(L, place):
                where[j] = q
            if slot:
                for j, q in enumerate(where):
                    if q[2] == "slot":
                        where[j] = (q[0] + dx, q[1], q[2])
                lanes = {i: (m + dx, y) for i, (m, y) in lanes.items()}
            bad = int(z > 4000)
        else:
            F = Field(w, y1 + 6)
            F.rect(0, 0, w, y0 - 2, 400)
            for b in spot.values():
                F.rect(b[0] - 3, b[1] - 3, b[2] + 3, b[3] + 3, 90)
            for _, P in W:
                F.line(P, 7, 60)
            for _, P in self.br:
                F.line([pt(*q) for q in P], 6, 40)
            for e in c["edge"]:
                F.line([pt(e[i] / 100, e[i + 1] / 100) for i in range(0, len(e), 2)], 1.5, 24)
            for j, q in enumerate(where):
                if q and q[2] != "in":
                    F.rect(q[0] - 4 - 8 * (q[2] == "end"), q[1] - 14, q[0] + items[j][0] + 4, q[1] + items[j][1] + 4, 400)
            a = [pt(p[2] / 100, p[3] / 100) for _, p in self.b.pads[self.b.at["J101"]]]; F.rect(min(x for x, _ in a), min(y for _, y in a) - 14, max(x for x, _ in a), max(y for _, y in a) + 14, 9)      # not on the contacts of the slot
            F.close(); by_hand = lambda j: [spot[who[j][1].split()[0]][2] + self.put[who[j][1]][0], spot[who[j][1].split()[0]][1] + self.put[who[j][1]][1]] if who[j][0] == "say" and who[j][1] in self.put else [self.side[who[j][1]]] if who[j][0] == "say" and who[j][1] in self.side else []; got, z, bad = settle([(*items[j], far, *by_hand(j)) for j in I], F, w, y1 + 2)
            if not got:
                return None
            for j, (x, y, a, e, d) in zip(I, got):
                B = items[j][2]; where[j] = (x, y, "l" if x + items[j][0] <= min(b[0] for b in B) + 6 else "r" if x >= max(b[2] for b in B) - 6 else "m")
            z += 2000 * bad + lost
        for j, q in enumerate(where):                                            # the board may have moved: the words inside a part go with it
            if q[2] == "in":
                where[j] = self.inner(who[j][1], items[j], self.ways(way, pt), pt) or q
        return z, dict(k=k, cx=cx, cy=cy, my=my, who=who, items=items, where=where, lanes=lanes, small=small, bad=bad)

    def paint(self, key, face, w, h, sheet, title, refs, quiet, other, near, say, num, way, tags, field, lines, still, k, cx, cy, my, who, items, where, lanes, small, bad):
        c, B = self.c, self.b; hh = h - self.LOW; out = []; used = set(); pt = lambda x, y: (round(w / 2 + (x - cx) * k, 1), round(my + (y - cy) * k, 1)); X = lambda v: pt(v / 100, 0)[0]; Y = lambda v: pt(0, v / 100)[1]; S = lambda v: round(v / 100 * k, 1)
        sees = lambda b: X(b[2]) > -60 and X(b[0]) < w + 60 and Y(b[3]) > -40 and Y(b[1]) < h; path = lambda p, z=0: "M" + "L".join(f"{X(p[i])} {Y(p[i + 1])}" for i in range(0, len(p), 2)) + ("z" if z else ""); spot = self.spots([*refs, *quiet, *near], pt)
        own = {B.at[r] for r in [*refs, *near]}; slot = B.at["J101"]; mine = {n for n, _ in way} | {t[2] for t in tags}; foot = [(n, p) for n, p in B.pads[slot] if (p[8] < 0 or p[8] == (self.last if face else 0)) and sees([p[2] - 1, p[3] - 1, p[2] + 1, p[3] + 1])]
        out.append(f'<path class="pcb" d="{"".join(path(e, 1) for e in c["edge"])}"/><path class="shade" d="' + "".join(f"M{X(q[0])} {Y(q[1])}H{X(q[2])}V{Y(q[3])}H{X(q[0])}z" for i, (r, b, *q) in enumerate(c["parts"]) if i not in own and b == face and r != "J101" and sees(q)) + f'"/><path class="shade f" d="{"".join(B.pad(p, X, Y, S) for n, p in foot if n not in mine)}"/>')
        g = "".join(f'<path class="pad t-{self.tone(n)}" d="{B.pad(p, X, Y, S)}"/>' for n, p in foot if n in mine); feet = f'<g class="part" data-r="J101">{g}</g>' if g else ""
        for n in field:
            m = B.net(n); g = "".join(f'<path class="sheet" d="{"".join(path(r, 1) for r in R)}"/>' for l, *R in c["areas"].get(m, []) if 0 < l < self.last); out.append(f'<g class="net t-{self.tone(n)}" data-n="{escape(n)}">{g}</g>')
        for r in near:                                                           # a part that only helps to find the place
            q = c["parts"][B.at[r]][2:]; x0, y0, x1, y1 = X(q[0]), Y(q[1]), X(q[2]), Y(q[3]); out.append(f'<g class="part land" data-r="{r}"><rect class="land" x="{x0}" y="{y0}" width="{x1 - x0:.1f}" height="{y1 - y0:.1f}" rx="2.5"/></g>')
        for n, T in sorted(lines.items()):                                       # the thin lines wait for the mouse
            T = [P for P in T if all(-40 < x < w + 40 and 0 < y < h for x, y in (pt(*q) for q in P))]
            if T:
                d = "".join(lead.curve(lead.square([pt(*p) for p in P], 6), 5) for P in T); out.append(f'<g class="net {"calm" if self.calm else "quiet"} t-{self.tone(n)}" data-n="{escape(n)}"><path class="wire"{f' style="stroke-width:{max(3.5, S(20)):.1f}px"' if self.calm else ""} d="{d}"/></g>')
        over = []; names = []; loud = self.loud | {r for q in say for r in q.split()} | {r for t in tags for r in refs if isinstance(t[0], list) and any(abs(x * 100 - p[2]) < p[4] and abs(y * 100 - p[3]) < p[5] for x, y in t[0] for _, p in B.pads[B.at[r]])}; taken = [[x, y, x + a, y + b] for (x, y, *_), (a, b, _) in zip(where, items)] + [spot[r] for r in refs]
        teamed = {r for q in say if " " in q for r in q.split()}
        ways, joined = self.join(self.ends(self.ways(way, pt), tags, who, where, pt), tags, lanes, pt, {q: self.flag(tags[q], where[j], items[j])[1] for j, (kind, q) in enumerate(who) if kind == "tag"}); self.k = k; signs = self.signs(refs, ways, pt); cut = lambda R, d: any(min(a[0], e[0]) - d < R[2] and max(a[0], e[0]) + d > R[0] and min(a[1], e[1]) - d < R[3] and max(a[1], e[1]) + d > R[1] for _, P in ways for a, e in zip(P, P[1:])); within = {q: rect_ for (kind, q), rect_ in zip(who, taken) if kind == "say"}; plates = []

        def number(r, b, s, P):
            """its number: in the middle, or beside the way that runs through it"""
            nm = self.name(r, b, s, P, X, Y)
            if not nm:
                return nm
            x, y, fs = (float(re.search(f' {k}="([^"]+)"', nm)[1]) for k in ("x", "y", "font-size")); n = width(r, fs); up = "rotate" in nm; R = [x - fs * .5, y - n / 2, x + fs * .5, y + n / 2] if up else [x - n / 2, y - fs * .5, x + n / 2, y + fs * .5]
            if not cut(R, 4):
                plates.append(R); return nm
            mid = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2); full = [q for q in ([X(p[2] - p[4] / 2), Y(p[3] - p[5] / 2), X(p[2] + p[4] / 2), Y(p[3] + p[5] / 2)] for p in P) if not (q[0] < mid[0] < q[2] and q[1] < mid[1] < q[3])] + ([within[r]] if r in within and within[r][0] > b[0] and within[r][2] < b[2] else []) + ([signs[r][5]] if r in signs else []); best = None
            for z in (fs, 11.5, 10.5):
                if z > fs:
                    continue
                n = width(r, z); xs = np.arange(b[0] + n / 2 + 3, b[2] - n / 2 - 2.9, 3); ys = np.arange(b[1] + z / 2 + 2, b[3] - z / 2 - 1.9, 2)
                for u in xs:
                    for v in ys:
                        Q = [u - n / 2, v - z * .5, u + n / 2, v + z * .5]
                        if not cut(Q, 5) and not any(Q[0] < f[2] + 1 and Q[2] > f[0] - 1 and Q[1] < f[3] + 1 and Q[3] > f[1] - 1 for f in full):
                            d = math.hypot(u - (b[0] + b[2]) / 2, v - (b[1] + b[3]) / 2)
                            if best is None or d < best[0]:
                                best = (d, u, v, z, Q)
                if best:
                    _, u, v, z, Q = best; plates.append(Q); return f'<g class="part over" data-r="{r}"><text class="on" x="{u:.1f}" y="{v:.1f}" font-size="{z:.1f}" font-weight="600" text-anchor="middle" dominant-baseline="central">{r}</text></g>'
            if r in signs:                                                       # no room for the number: its sign is there, its words name it
                return ""
            if r in self.pale:                                                   # under the way: its number stands beside it
                q = next((q for q in self.beside if r in q.split()), r)
                if len(q.split()) > 2 or not beside(r):
                    self.rowed.setdefault(q, [])
                return ""
            plates.append(R); return nm

        def body(r, cls):
            i = B.at[r]; _, b, *q = c["parts"][i]; x0, y0, x1, y1 = X(q[0]), Y(q[1]), X(q[2]), Y(q[3]); pads = ""
            for n, p in B.pads[i]:
                t = "gnd" if n == "GND" else self.tone(n); off = n.startswith("unconnected-") or not n or f"{r}.{p[1]}" not in sheet.pin; pads += f'<path class="pad {"off" if off else "minus" if t == "gnd" else "t-" + t}" d="{B.pad(p, X, Y, S)}"/>'
                if not off and not cls:
                    used.add(t)
            rim = "" if r[:2] == "TP" else f'<rect class="body" x="{x0}" y="{y0}" width="{x1 - x0:.1f}" height="{y1 - y0:.1f}" rx="2.5"/>'; edge = rim.replace('class="body"', 'class="body edge"'); s = spot[r]; hit = "" if "quiet" in cls else f'<rect class="hit" x="{s[0] - 3:.1f}" y="{s[1] - 3:.1f}" width="{s[2] - s[0] + 6:.1f}" height="{s[3] - s[1] + 6:.1f}"/>'
            nm = "" if r[:2] == "TP" else number(r, [x0, y0, x1, y1], s, [p for _, p in B.pads[i]]); return f'<g class="part{cls}{" dnp" if "DNP" in Sheet.lib.part[r][1] else ""}" data-r="{r}">{hit}{rim}{pads}{edge}{nm if "quiet" in cls else ""}</g>', nm
        called = set()

        def beside(r):
            """its number outside: where neither a part nor a way nor words stand"""
            b = spot[r]; n = width(r, 11) + 4; my_ = (b[1] + b[3]) / 2; mx = (b[0] + b[2]) / 2; over_ = lambda q, z: max(0, min(q[2], z[2]) - max(q[0], z[0])) * max(0, min(q[3], z[3]) - max(q[1], z[1])); hit = lambda q: sum(over_(q, z) for z in taken if z is not b) + 300 * cut(q, 3); Q = min(([b[2] + 3, my_ - 7, b[2] + 3 + n, my_ + 7], [b[0] - 3 - n, my_ - 7, b[0] - 3, my_ + 7], [mx - n / 2, b[1] - 16, mx + n / 2, b[1] - 2], [mx - n / 2, b[3] + 2, mx + n / 2, b[3] + 16]), key=hit)
            if hit(Q) > (2 if r in teamed or r in self.pale else 1e9):
                return False
            called.add(r); taken.append(Q); over.append(f'<g class="call" data-r="{r}"><text class="code" x="{(Q[0] + Q[2]) / 2:.1f}" y="{Q[3] - 3.2:.1f}" font-size="11" text-anchor="middle">{r}</text></g>'); return True
        for r in small + [r for r in refs if r in teamed and not self.fits(r, spot[r])]:      # a part without words, or one of a group, and too small for its number: the number beside it
            beside(r)
        self.rowed = {}
        lift = len(out); twigs = [(n, [pt(*q) for q in P]) for n, P in self.br]
        if ways:
            out.append("".join(f'<path class="wayb" d="{lead.curve(P, 9)}"/>' for _, P in ways))
        out.append(feet)
        if twigs:                                                                # to the pads beside the way
            out.append("".join(f'<path class="wayb br" d="{lead.curve(P, 6)}"/>' for _, P in twigs) + "".join(f'<path class="way br t-{self.tone(n)}" d="{lead.curve(P, 6)}"/>' for n, P in twigs))
        if ways:                                                                 # the way of the current runs under the parts as one line
            used |= {self.tone(n) for n, _ in ways}
            for n, deep in sorted(dict.fromkeys((n, z) for (n, _), z in zip(ways, self.deep)), key=lambda q: not q[1]):      # the ways inside the board lie under the others
                d = "".join(lead.curve(P, 9) for (m, P), z in zip(ways, self.deep) if m == n and z == deep); clear = f'<path class="wayb" d="{d}"/>' if not deep and any(self.deep) else ""; out.append(f'<g class="net t-{self.tone(n)}" data-n="{escape(n)}"><path class="hit" d="{d}"/>{clear}<path class="way{" deep" if deep else ""}{" s" if self.tone(n) in ("sig", "sigb", "sigc") else ""}" d="{d}"/></g>')
        for r in sorted(refs, key=lambda r: -(spot[r][2] - spot[r][0]) * (spot[r][3] - spot[r][1])):
            a, b = body(r, "" if (r in loud or not say) and r not in self.pale else " mild"); out.append(a); names.append(b if (r in loud or not say) and r not in self.pale else b.replace('class="on"', 'class="on far"'))
        if ways:
            nets = {n for n, _ in ways}; mates = [spot[r] for r in refs if any(n in nets for n, _ in B.pads[B.at[r]])]      # over the parts that belong to the way; under the others it stays hidden
            out.append(f'<clipPath id="c-{key}">' + "".join(f'<rect x="{b[0] - 2:.1f}" y="{b[1] - 2:.1f}" width="{b[2] - b[0] + 4:.1f}" height="{b[3] - b[1] + 4:.1f}"/>' for b in mates) + f'</clipPath><g clip-path="url(#c-{key})">' + "".join(f'<path class="way ghost{" deep" if z else ""}{" s" if self.tone(n) in ("sig", "sigb", "sigc") else ""} t-{self.tone(n)}" d="{lead.curve(P, 9)}"/>' for (n, P), z in zip(ways, self.deep)) + "</g>" + "".join(self.sign(*q) for q in signs.values()))
        out += names
        for q in self.rowed:
            R = [r for r in q.split() if r in spot and r not in called]
            if not R:
                continue
            L = [spot[r] for r in R]; b = [min(s[0] for s in L), min(s[1] for s in L), max(s[2] for s in L), max(s[3] for s in L)]; words = self.tag(" ".join(R)) if len(R) > 1 else R[0]; n = width(words, 11) + 4; mx, my_ = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2; area = lambda a, z: max(0, min(a[2], z[2]) - max(a[0], z[0])) * max(0, min(a[3], z[3]) - max(a[1], z[1]))
            Q = min([q for d in ((7, 14, 22, 30) if len(R) > 2 else (7, 12)) for q in ([b[2] + d, my_ - 7, b[2] + d + n, my_ + 7], [b[0] - d - n, my_ - 7, b[0] - d, my_ + 7], [mx - n / 2, b[1] - 11 - d, mx + n / 2, b[1] + 3 - d], [mx - n / 2, b[3] - 3 + d, mx + n / 2, b[3] + 11 + d])], key=lambda a: sum(area(a, z) for z in taken) + 300 * cut(a, 3))
            if sum(area(Q, z) for z in taken) + 300 * cut(Q, 3) < 3:
                names_ = [f'data-r="{r}"' for r in R]; out[:] = [z for z in out if not (z.startswith('<g class="part over"') and any(u in z for u in names_))]; taken.append(Q); over.append(f'<g class="call" data-r="{" ".join(R)}"><text class="code" x="{(Q[0] + Q[2]) / 2:.1f}" y="{Q[3] - 3.2:.1f}" font-size="11" text-anchor="middle">{words}</text></g>')
        if ways:                                                      # the heads of the arrows: in the middle of every free piece of the way
            big = [r for r in refs if min(spot[r][2] - spot[r][0], spot[r][3] - spot[r][1]) > 46 and max(spot[r][2] - spot[r][0], spot[r][3] - spot[r][1]) > 70]; dark = [[b[0] - 7, b[1] - 7, b[2] + 7, b[3] + 7] for r, b in spot.items() if r in refs and r not in big] + [[q[0] - 6, q[1] - 6, q[2] + 6, q[3] + 6] for r in big for q in self.solid(r, pt)[1:]] + [[q[5][0] - 8, q[5][1] - 8, q[5][2] + 8, q[5][3] + 8] for q in signs.values()] + [[q[0] - 9, q[1] - 7, q[2] + 9, q[3] + 7] for q in plates] + [[q[0] - 9, q[1] - 9, q[2] + 9, q[3] + 9] for q in (self.flag(tags[q], where[j], items[j]) for j, (kind, q) in enumerate(who) if kind == "tag")]; heads = []
            for n, P in ways:
                if n in still:
                    continue
                D = []
                for a, b in zip(P, P[1:]):
                    l = math.dist(a, b)
                    for i in range(int(l / 3) + 1):
                        f = min(1, i * 3 / l) if l else 0; D.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, (b[0] - a[0]) / (l or 1), (b[1] - a[1]) / (l or 1), min(i * 3, l - i * 3) > 8))
                run = []; free = lambda q: q and q[4] and not any(d[0] < q[0] < d[2] and d[1] < q[1] < d[3] for d in dark)
                for q in D + [None]:
                    if free(q) and (not run or math.dist(run[-1][:2], q[:2]) < 30):
                        run.append(q); continue
                    if len(run) > 3:
                        m = max(1, round(len(run) / (50 if self.tone(n) in ("sig", "sigb", "sigc") else 42))); heads += [(len(run), run[int(len(run) * (j + .5) / m)][:4]) for j in range(m)]
                    run = [q] if free(q) else []
            keep = []
            for l, q in sorted(heads, key=lambda q: -q[0]):                       # two heads never stand close together
                if all(math.dist(q[:2], p[:2]) > (60 if l < 12 else 24) for p in keep):
                    keep.append(q)
            out += [arrow(*q) for q in keep]
        # the words
        rect = lambda j: (where[j][0], where[j][1], where[j][0] + items[j][0], where[j][1] + items[j][1]); S_ = {"l": "r", "r": "l", "t": "b", "b": "t", "m": "lrtb"}; gap = lambda R, b: math.hypot(max(0, b[0] - R[2], R[0] - b[2]), max(0, b[1] - R[3], R[1] - b[3])); ask = []; teams = {}
        for j, (kind, q) in enumerate(who):
            if kind == "say" and where[j][2] != "in" and (len(q.split()) > 1 or min(gap(rect(j), spot[r]) for r in q.split()) > 5):
                left = q.split(); R = rect(j); heap = []; team = self.team(left, spot, refs)
                if team:
                    teams[q] = team; ask.append((j, R, [q], S_.get(where[j][2], "lrtb"))); continue
                if len(left) > 3:                                                # a bank of four and more: the range of its numbers says it all
                    left = [min(left, key=lambda r: gap(R, spot[r]))]
                while left:                                                      # parts side by side need only one line
                    row = [left.pop(0)]
                    for a in row:
                        for b in [b for b in left if gap(spot[a], spot[b]) < 17]:
                            left.remove(b); row.append(b)
                    heap.append(min(row, key=lambda r: gap(R, spot[r])))
                ask.append((j, R, heap, S_.get(where[j][2], "lrtb")))
        flag, tips = {}, {}
        for j, (kind, q) in enumerate(who):
            if kind == "tag":
                flag[j] = R = self.flag(tags[q], where[j], items[j]); a, e = min((lead2(R, b) for b in items[j][2]), key=lambda z: math.dist(*z))
                if q not in lanes and where[j][2] != "end" and abs(a[0] - e[0]) > 3 and abs(a[1] - e[1]) > 3:
                    tips[f"{j} @"] = (e[0] - 1.5, e[1] - 1.5, e[0] + 1.5, e[1] + 1.5); ask.append((j, R, [f"{j} @"], "R" if e[0] > R[2] else "L" if e[0] < R[0] else "B" if e[1] > R[3] else "T"))
        rim = [rect(j) for j, _ in enumerate(who) if j not in {a[0] for a in ask}]; got = maze.leaders(ask, {**{r: spot[r] for r in refs}, **teams, **tips}, [P for _, P in ways + twigs], w, hh, TITLE + 2, rim, solid={r: [teams[r]] if r in teams else [tips[r]] if r in tips else self.solid(r, pt) for a in ask for r in a[2]}) if ask else {}; out[lift:lift] = [f'<rect class="team" x="{b[0]:.1f}" y="{b[1]:.1f}" width="{b[2] - b[0]:.1f}" height="{b[3] - b[1]:.1f}" rx="6"/>' for b in teams.values()]
        for j, (kind, q) in enumerate(who):
            x, y, s = where[j][:3]; iw, ih, boxes = items[j]
            if kind == "say":
                t = say[q].split("|"); nr = num.get(q.split()[0]); an, tx = {"l": ("end", x + iw), "r": ("start", x)}.get(s, ("middle", x + iw / 2)); first = width(t[0], ROLE); b = ""; line = "".join(f'<path class="leadb" d="{lead.curve(P, 4)}"/>' for P in got.get(j, [])) + "".join(f'<path class="lead" d="{lead.curve(P, 4)}"/>' for P in got.get(j, [])) + "".join(f'<circle class="dot" cx="{P[-1][0]:.1f}" cy="{P[-1][1]:.1f}" r="2.8"/>' for P in got.get(j, []))
                if nr:
                    b = badge(x + 9 if an == "start" else x + iw - first - 13 if an == "end" else x + iw / 2 - first / 2 - 2, y + 8.5, nr)
                row = lambda i: tx + (22 if an == "start" and nr and i == 0 else 11 if an == "middle" and nr and i == 0 else 0)
                over.append(f'<g class="call" data-r="{q}">{line}{b}' + "".join(f'<text class="role" x="{row(i):.1f}" y="{y + 13 + 16 * i:.1f}" font-size="{ROLE}" font-weight="600" text-anchor="{an}">{escape(z)}</text>' for i, z in enumerate(t)) + f'<text class="code" x="{tx:.1f}" y="{y + 12.5 + 16 * len(t):.1f}" font-size="{CODE}" text-anchor="{an}">{escape(self.tag(q).split(" · ")[-1] if s == "in" else self.tag(q))}</text></g>')
            else:
                p, words, n, nr, sub, big, to = tags[q]; t = words.split("|"); sb = sub.split("|") if sub else []; fs = 14 if big else 12.5; lh = 18 if big else 16; R = flag[j]; bx, y, tw, th = R[0], R[1], R[2] - R[0], R[3] - R[1]; a, e = min((lead2(R, b) for b in boxes), key=lambda q: math.dist(*q)); tone = self.tone(n); used.add(tone); P = [a, e]; d = f"M{a[0]:.1f} {a[1]:.1f}L{e[0]:.1f} {e[1]:.1f}"
                if q in lanes:                                                   # to the slot: down from the contact, aside, down to the words
                    m_, ly = lanes[q]; m_ = e[0] if abs(m_ - e[0]) < 2.5 else m_; P = [e, (m_, y)] if m_ == e[0] else [e, (e[0], ly), (m_, ly), (m_, y)]; P = P[::-1]; d = lead.curve(P, 4)
                elif got.get(j):
                    P = [list(z) for z in got[j][0]]; v = P[-1][0] == P[-2][0]; P[-2][not v] = e[not v]; P[-1] = list(e); o = P[0]; lev = o[0] < R[0] or o[0] > R[2]; start = [R[0] if o[0] < R[0] else R[2], o[1]] if lev else [o[0], R[1] if o[1] < R[1] else R[3]]; P = [start] + P
                    P = [z for i, z in enumerate(P) if not 0 < i < len(P) - 1 or not (P[i - 1][0] == z[0] == P[i + 1][0] or P[i - 1][1] == z[1] == P[i + 1][1])]; d = lead.curve(P, 4)
                head = ""
                if to and math.dist(P[0], P[1]) + math.dist(P[-2], P[-1]) > 12:   # an arrow: into the pin or to the words
                    u, v = (P[-2], P[-1]) if to > 0 else (P[1], P[0]); l = math.dist(u, v) or 1; dx, dy = (v[0] - u[0]) / l, (v[1] - u[1]) / l; x1, y1 = v[0] + dx * (1 if to > 0 else -1), v[1] + dy * (1 if to > 0 else -1); head = f'<path class="ah" d="M{x1:.1f} {y1:.1f}L{x1 - 9 * dx - 5 * dy:.1f} {y1 - 9 * dy + 5 * dx:.1f}L{x1 - 9 * dx + 5 * dy:.1f} {y1 - 9 * dy - 5 * dx:.1f}z"/>'
                s_ = " s" if tone in ("sig", "sigb", "sigc") else ""
                if where[j][2] == "end":                                         # the way itself leads here
                    line = ""
                elif q in joined:                                                # the way runs on to the words
                    line = ""
                elif q in lanes:                                                 # to the slot: as thick as the way
                    m = max(zip(P, P[1:]), key=lambda z: math.dist(*z) if z[0][0] == z[1][0] else 0); line = f'<path class="wayb{s_}" d="{d}"/><path class="way{s_}" d="{d}"/>' + (arrow((m[0][0] + m[1][0]) / 2, (m[0][1] + m[1][1]) / 2, 0, -1 if to > 0 else 1) if to else "")
                else:
                    line = f'<path class="tieb" d="{d}"/><path class="tie" d="{d}"/>' + ("" if head and to > 0 else f'<circle class="tip" cx="{e[0]:.1f}" cy="{e[1]:.1f}" r="3.6"/>') + head
                over.append(f'<g class="port t-{tone}" data-n="{escape(n)}">{line}<rect class="tag" x="{bx:.1f}" y="{y:.1f}" width="{tw:.1f}" height="{th}" rx="5"/>' + "".join(f'<text x="{bx + tw / 2:.1f}" y="{y + (18 if big else 15.5) + lh * i:.1f}" font-size="{fs}" font-weight="600" text-anchor="middle">{escape(z)}</text>' for i, z in enumerate(t))
                            + "".join(f'<text class="low" x="{bx + tw / 2:.1f}" y="{y + lh * len(t) + 13 + 13 * i:.1f}" font-size="11.5" text-anchor="middle">{escape(z)}</text>' for i, z in enumerate(sb)) + (badge(bx + 1, y + 1, nr) if nr else "") + "</g>")
        for r in near:
            b = spot[r]; n = width(r, 12) + 8; v = [max(b[0], 4), max(b[1], TITLE + 2), min(b[2], w - 4), min(b[3], hh - 2)]; Q = [(x, y, x + n, y + 18) for x in ((v[0] + v[2] - n) / 2, v[0] + 3, v[2] - n - 3) for y in ((v[1] + v[3]) / 2 - 9, v[1] + 3, v[3] - 21) if v[2] - v[0] > n + 4 and v[3] - v[1] > 22]; full = [rect(j) for j in range(len(who))] + [spot[z] for z in refs] + [[min(a[0], z[0]) - 5, min(a[1], z[1]) - 5, max(a[0], z[0]) + 5, max(a[1], z[1]) + 5] for _, P in ways for a, z in zip(P, P[1:])]
            if Q:
                x, y, *_ = min(Q, key=lambda q: sum(max(0, min(q[2], z[2]) - max(q[0], z[0])) * max(0, min(q[3], z[3]) - max(q[1], z[1])) for z in full)); over.insert(0, f'<g class="part over" data-r="{r}"><text class="on far" x="{x + n / 2:.1f}" y="{y + 13.5:.1f}" font-size="12" text-anchor="middle">{r}</text></g>')
        out += over
        for r in quiet:                                                          # on the other side of the card, or not a part of this story: only when it is asked for
            out.append(body(r, " quiet back" if r in other else " quiet")[0])
        return f'<svg class="brd plan" viewBox="0 0 {w} {h}" data-face="{face}" role="img" aria-label="Плата">{"".join(out)}{self.frame(w, h, hh, face, title, used, refs, other, k, cx, cy, my)}</svg>'

    def frame(self, w, h, hh, face, title, used, refs, other, k, cx, cy, my):
        """the line above the picture, the legend below it, the place on the card"""
        c = self.c; out = [f'<rect class="strip" x="-400" y="-300" width="{w + 800}" height="{300 + TITLE - 2}"/><text class="role" x="12" y="18" font-size="14.5" font-weight="700">{escape(title)}</text>{f'<text class="lg" x="{w - 12}" y="18" font-size="12" text-anchor="end">наведи на деталь: загорятся её дорожки</text>' if self.hint else ""}<rect class="strip" x="-400" y="{hh}" width="{w + 800}" height="{self.LOW + 300}"/>']; lw = 104; f = lw / (c["w"] / 100); lh = c["h"] / 100 * f; lx, ly = w - lw - 8, hh + 3; x, y = 14, hh + 15
        if any(r[:2] == "TP" for r in refs):
            used.add("tp")
        for q, words in (*HUES[:-1], ("sigc", "сигнал"), ("sigb", "сигнал"), HUES[-1], ("tp", "место для измерения")):
            words = self.legend.get(q, words)
            if q in used and words:
                n = 25 + width(words, 12, 400) + 16
                if x + n > lx - 10:
                    break
                i = f'<circle class="tpc" cx="{x + 7.5:.1f}" cy="{y}" r="5.5"/>' if q == "tp" else f'<rect class="hue{" minus" if q == "gnd" else " t-" + q}" x="{x:.1f}" y="{y - 5.5}" width="16" height="11" rx="2"/>'; out.append(f'{i}<text class="lg" x="{x + 23:.1f}" y="{y + 4.2:.1f}" font-size="12">{words}</text>'); x += n
        for i, L in enumerate(self.low):                                         # names as buttons: a click shows the part, through the card too
            y = hh + 37 + ROW * i; last = None
            for x, kind, s in L:
                if kind == "chip":
                    n = width(s, 12, 600) + 12; last = s; out.append(f'<g class="call chip" data-r="{s}"><rect x="{x:.1f}" y="{y - 13}" width="{n:.1f}" height="18" rx="4"/><text class="lg" x="{x + n / 2:.1f}" y="{y}" font-size="12" font-weight="600" text-anchor="middle">{s}</text></g>')
                else:
                    out.append(f'<text class="{kind}" x="{x:.1f}" y="{y}" font-size="12">{escape(s)}</text>')
        a0, b0, a1, b1 = max(0, cx - w / 2 / k), max(0, cy - (my - TITLE) / k), min(c["w"] / 100, cx + w / 2 / k), min(c["h"] / 100, cy + (hh - my) / k)
        out.append(f'<g class="loc"><rect class="lb" x="{lx}" y="{ly:.1f}" width="{lw}" height="{lh:.1f}" rx="2"/><rect class="lv" x="{lx + a0 * f:.1f}" y="{ly + b0 * f:.1f}" width="{(a1 - a0) * f:.1f}" height="{(b1 - b0) * f:.1f}"/><text class="lg" x="{lx + lw / 2}" y="{ly + lh + 12:.1f}" font-size="11" text-anchor="middle">место на карте</text></g>'); return "".join(out)
