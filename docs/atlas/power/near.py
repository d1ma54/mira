"""A place of the card with the words on it: every word stands beside its part, a short straight line ties the two. The card takes the whole width of the picture.
Where each word goes is searched for: it covers no part of the page, no way of the current and no other word, its line crosses nothing, and the card is drawn as large as that allows."""
import math
import os
import re
import sys

import numpy as np

import lead
from draw import width
from plan import spread, stairs
from window import EDGE, H, LOW, TOP, W, Window

GAPS = (11, 17, 25, 35, 47, 61, 79, 99, 123, 151, 183)
VOLT = dict(v24="24 В", aon="3,3 В", v5="5 В", v3="3,3 В", p18="18 В", n18="−18 В", gnd="0 В")     # a supply at the leg of a part
KEEP = 90                                                                       # so many places of every word are tried against those of the others


class Near(Window):
    NAMES = 0

    # ---- the places a word may take
    def shapes(self, it, k):
        """places for these words round their part, the corner of the card at 0, 0 -> rectangles, the four points of the line from the words to the part, what each costs, its side"""
        w, h = it["w"], it["h"]; tag = bool(it.get("tag")); R, P, C, S = [], [], [], []
        if it["q"] in self.hand:                                                 # put by hand
            x, y, s, L = self.hand[it["q"]]; x, y = x * k, y * k; r = {"in": (x - w / 2, y - h / 2, x + w / 2, y + h / 2), "r": (x, y - h / 2, x + w, y + h / 2), "l": (x - w, y - h / 2, x, y + h / 2), "t": (x - w / 2, y - h, x + w / 2, y), "b": (x - w / 2, y, x + w / 2, y + h)}[s]; dx, dy = {"r": (-4, 0), "l": (4, 0), "t": (0, 4), "b": (0, -4), "in": (0, 0)}[s]; p = [(x + dx, y + dy)][:len(L) < 3] + [(u * k, v * k) for u, v in L]; p += [p[-1]] * (4 - len(p)); return np.array([r]), np.array([p[:4]]), np.array([0.]), np.array([s])
        if it.get("col"):                                                        # the whole place from the pins to the far edge of the column
            s = it["pin"][0]; lev = s in "lr"; x0, y0, x1, y1 = (v * k for v in it["at"][0][0][0]); sg = -1 if s in "lt" else 1; wall = {"l": x0, "r": x1, "t": y0, "b": y1}[s]; lo, hi = (y0, y1) if lev else (x0, x1); m = (lo + hi) / 2; size, deep = (h, w) if lev else (w, h); n = len(it["col"]); own = self.box[it["refs"][0]]; rim = {"l": min(wall, own[0] * k), "r": max(wall, own[2] * k), "t": min(wall, own[1] * k), "b": max(wall, own[3] * k)}[s]
            for g in (22 + 8 * n, 32 + 8 * n, 44 + 8 * n, 58 + 8 * n, 76 + 8 * n, 100 + 8 * n):
                for d in range(-160, 161, 8):
                    a, e = sorted((rim + sg * 4.5, wall + sg * (g + deep))); u, v = min(lo, m + d - size / 2), max(hi, m + d + size / 2); R.append((a, u, e, v) if lev else (u, a, v, e)); q = [(wall + sg * g, m + d)] + [(wall, m)] * 3; P.append(q if lev else [(v, u) for u, v in q]); C.append(.35 * g + .14 * abs(d)); S.append(s)
            return np.array(R), np.array(P), np.array(C), np.array(S)
        if not tag and len(it["refs"]) == 1 and it["major"] and not it.get("side"):
            i = self.b.at[it["refs"][0]]; x0, y0, x1, y1 = (v / 100 * k for v in self.c["parts"][i][2:6]); pads = [((p[2] - p[4] / 2) / 100 * k, (p[3] - p[5] / 2) / 100 * k, (p[2] + p[4] / 2) / 100 * k, (p[3] + p[5] / 2) / 100 * k) for _, p in self.b.pads[i]] if it["refs"][0][0] in "RLDF" or self.caps else []
            if x1 - x0 > w + 10 and y1 - y0 > h + 10 and self.c["parts"][i][1] == self.sd:
                for fy, z in ((.5, 0), (1, .5), (0, 1), (.8, .5), (.2, 1)):
                    for fx, q in ((.5, 0), (0, 2), (1, 2)):
                        x = x0 + 5 + (x1 - x0 - w - 10) * fx; y = y0 + 5 + (y1 - y0 - h - 10) * fy
                        if not any(p[0] < x + w + 2 and p[2] > x - 2 and p[1] < y + h + 2 and p[3] > y - 2 for p in pads):
                            m = (x + w / 2, y); R.append((x, y, x + w, y + h)); P.append([m] * 4); C.append(z + q - 30); S.append("in")
        legs, core_ = [], None
        if not tag and len(it["refs"]) == 1 and it["refs"][0][0] in "UQ":        # a chip: the line ends at its body, or at a leg when one stands there
            i = self.b.at[it["refs"][0]]; core_ = [v / 100 * k for v in self.c["parts"][i][2:6]]; legs = [((p[2] - p[4] / 2) / 100 * k, (p[3] - p[5] / 2) / 100 * k, (p[2] + p[4] / 2) / 100 * k, (p[3] + p[5] / 2) / 100 * k) for _, p in self.b.pads[i]]
        for b in it["at"][0][0]:
            x0, y0, x1, y1 = (v * k for v in b)
            for s in "lrtb":
                if s not in (it.get("side") or it.get("pin") or "lrtb"):
                    continue
                lev = s in "lr"; lo, hi = (y0, y1) if lev else (x0, x1); size, deep = (h, w) if lev else (w, h); sg = -1 if s in "lt" else 1; wall = {"l": x0, "r": x1, "t": y0, "b": y1}[s]; m = (lo + hi) / 2
                if core_ and (core_[2] - core_[0] if not lev else core_[3] - core_[1]) > 12:
                    lo, hi = (max(lo, core_[1]), min(hi, core_[3])) if lev else (max(lo, core_[0]), min(hi, core_[2])); m = (lo + hi) / 2
                edge_ = {"l": core_[0], "r": core_[2], "t": core_[1], "b": core_[3]}[s] if core_ else wall; end = lambda u, w=wall, e=edge_, lv=lev: w if not core_ or any((p[1] if lv else p[0]) - 1 <= u <= (p[3] if lv else p[2]) + 1 and min(abs((p[0] if lv else p[1]) - w), abs((p[2] if lv else p[3]) - w)) < 3 for p in legs) else e
                half = max(0, (hi - lo) / 2 - 5)
                along = [(m, 0)] if tag or half < 3 else [(m, 0), (m - half * .5, 3), (m + half * .5, 3), (m - half, 6), (m + half, 6)]; o = size / 2 - (8 if lev else 12); slide = [(0, 0)] if o < 4 else [(0, 0), (-o, 2), (o, 2)] if lev else [(0, 0), (-o / 2, 1), (o / 2, 1), (-o, 2), (o, 2)]

                def put(near, mid, pts, z):
                    a, e = sorted((near, near + sg * deep)); R.append((a, mid - size / 2, e, mid + size / 2) if lev else (mid - size / 2, a, mid + size / 2, e)); P.append(pts if lev else [(v, u) for u, v in pts]); C.append(z); S.append(s)
                for u, z0 in along:
                    for d, z1 in slide:
                        for g in GAPS:
                            a = wall + sg * g; put(a, u + d, [(a - sg * 4, u), (a - sg * 4, u), (end(u), u), (end(u), u)], z0 + z1 + .3 * g + (0 if lev else 3))
                for q in (9, 16, 23, 30, 37) if tag else (9, 18):                # a line with one step
                    for d in range(8, 150 if tag else 90, 8):
                        for d in (-d, d):
                            if abs(d) > size / 2 - 7:
                                for g in (q + 9, q + 20, q + 40):
                                    a = wall + sg * g; put(a, m + d, [(a - sg * 4, m + d), (wall + sg * q, m + d), (wall + sg * q, m), (end(m), m)], .3 * g + .12 * abs(d) + (8 if tag else 26))
        return np.array(R), np.array(P), np.array(C), np.array(S)

    def stems(self, refs, rects, way, ends, k):
        """a pad on the ground gets the sign of the drawing on a short line beside it: below it, else to its side, else on it -> {(part, pad): (x mm, y mm of the edge it leaves, side)}"""
        B = self.b; out = {}; busy = [(r, list(b)) for r, b in rects.items()] + [("", [min(a[0], b[0]) - w / k, min(a[1], b[1]) - w / k, max(a[0], b[0]) + w / k, max(a[1], b[1]) + w / k]) for L, w in ((way, 5.5), ([q[:2] for q in [*self.twig, *self.thin]], 4)) for n, P in L for a, b in zip(P, P[1:])] + [("", [x - 14 / k, y - 14 / k, x + 14 / k, y + 14 / k]) for (x, y), _ in self.letters] + [("", [e["p"][0] + e["off"][0] / k, e["p"][1] + e["off"][1] / k, e["p"][0] + e["off"][2] / k, e["p"][1] + e["off"][3] / k]) for e in ends if e.get("off")]
        for r in refs:
            P = B.pads[B.at[r]]
            if r[0] not in "RCLDF" or r[:2] == "RN" or len(P) != 2:
                continue
            for n, p in P:
                if n != "GND" or f"{r}.{p[1]}" in self.nostem or any(m == "GND" and any(min(a[0], b[0]) < (p[2] + p[4] / 2) / 100 and max(a[0], b[0]) > (p[2] - p[4] / 2) / 100 and min(a[1], b[1]) < (p[3] + p[5] / 2) / 100 and max(a[1], b[1]) > (p[3] - p[5] / 2) / 100 for a, b in zip(W_, W_[1:])) for m, W_ in way):
                    continue
                x, y, w, h = (v / 100 for v in p[2:6]); q = next(q for _, q in P if q is not p); lev = abs(p[2] - q[2]) > abs(p[3] - q[3]); case = [v / 100 for v in self.c["parts"][B.at[r]][2:6]]; out_ = ("l" if p[2] < q[2] else "r") if lev else "t" if p[3] < q[3] else "b"; best = None
                top = y if lev or out_ == "b" or case[1] - (y - h / 2) < 7 / k else (y - h / 2 + case[1]) / 2        # the free end of the upper pad
                for s, dx in (("b", 0), ("b", -w / 4 if out_ == "l" else w / 4), ("b", w / 4 if out_ == "l" else -w / 4), (out_, 0)) if lev else (("b", 0), ("r", 0), ("l", 0)) if out_ == "b" else (("r", 0), ("l", 0)):
                    e = (x + dx, y + h / 2) if s == "b" else (x + (w / 2 if s == "r" else -w / 2), top); long = 10 / k if s == "b" else max(10 / k, (case[2] - e[0] if s == "r" else e[0] - case[0]) + 9 / k); R = [e[0] - 9 / k, e[1], e[0] + 9 / k, e[1] + 17 / k] if s == "b" else [e[0] + (0 if s == "r" else -long - 9 / k), e[1] - 3 / k, e[0] + (long + 9 / k if s == "r" else 0), e[1] + 15 / k]; sign = R if s == "b" else [e[0] + (long - 7 / k if s == "r" else -long - 7 / k), e[1] + 2 / k, e[0] + (long + 7 / k if s == "r" else -long + 7 / k), R[3]]
                    if R[3] < self.c["h"] / 100 and R[0] > 0 and R[2] < self.c["w"] / 100 and not (sign[0] < case[2] - 1 / k and sign[2] > case[0] + 1 / k and sign[1] < case[3] - 1 / k and sign[3] > case[1] + 1 / k) and not any(o[0] < R[2] and o[2] > R[0] and o[1] < R[3] and o[3] > R[1] and i != r for i, o in busy):
                        best = (*e, s, long); busy.append(("", R)); break
                out[r, str(p[1])] = best
        self.supply = {}
        for q in self.volts:                                                     # a leg that stands on a supply: a short line and the volts, as on the drawing; "R1.2>r": to this side
            q, _, want = q.partition(">"); r, i = q.rsplit(".", 1); n, p = next((n, p) for n, p in B.pads[B.at[r]] if str(p[1]) == i); x, y, w, h = (v / 100 for v in p[2:6]); t = VOLT[self.tone(n)]; tw = (width(t, 12, 600) + 14) / k; b = rects.get(r) or self.box[r]; near = {"l": x - w / 2 - b[0], "r": b[2] - x - w / 2, "t": y - h / 2 - b[1], "b": b[3] - y - h / 2}; best = None
            for z, s in sorted((v, s) for s, v in near.items() if not want or s == want):
                D_ = [v / 100 for v in self.c["parts"][B.at[r]][2:6]] if self.short and r in self.ends else [x - w / 2, y - h / 2, x + w / 2, y + h / 2]; e = {"l": (D_[0], y), "r": (D_[2], y), "t": (x, D_[1]), "b": (x, D_[3])}[s]; R = {"l": [e[0] - tw, y - 8 / k, e[0], y + 8 / k], "r": [e[0], y - 8 / k, e[0] + tw, y + 8 / k], "t": [x - tw / 2, e[1] - 25 / k, x + tw / 2, e[1]], "b": [x - tw / 2, e[1], x + tw / 2, e[1] + 25 / k]}[s]; bad = 9 * z + sum(1 for i_, o in busy if i_ != r and o[0] < R[2] and o[2] > R[0] and o[1] < R[3] and o[3] > R[1]) + .1 * "lrtb".index(s)
                if best is None or bad < best[0]:
                    best = (bad, e, s, R)
            busy.append(("", best[3])); self.supply[q] = (*best[1], best[2], t, self.tone(n))
        return out

    def rind(self, r, pt, v, R):
        """where the thick line stops at a part with two ends: at its body when the pads stand out of it, else between the pads"""
        b, *P = self.solid(r, pt); lo, hi = (min(p[1] for p in P), max(p[3] for p in P)) if v else (min(p[0] for p in P), max(p[2] for p in P)); a, e = (b[1], b[3]) if v else (b[0], b[2]); return R if a - lo < 2 or hi - e < 2 else [R[0], a, R[2], e] if v else [a, R[1], e, R[3]]

    def column(self, items):
        """two or more names on one side of a chip stand in one straight column, their lines never cross"""
        group = {}
        for it in items:
            if it.get("tag") and len(it.get("side") or it["pin"]) == 1 and it["q"] not in (self.hand or {}):
                group.setdefault((it["refs"][0], (it.get("side") or it["pin"])[0]), []).append(it)
        for (r, s), L in group.items():
            if len(L) < 2:
                continue
            lev = s in "lr"; at = lambda it: sum(p[3 if lev else 2] for p in it["pins"]) / len(it["pins"]) / 100; L = sorted(L, key=at); w = max(it["w"] for it in L); b = [it["at"][0][0][0] for it in L]
            if lev:
                for it in L:
                    it["w"] = w
            for it in L:
                items.remove(it)
            items.append(dict(q=L[0]["q"], refs=[r], lines=[], w=w if lev else sum(it["w"] for it in L) + 9 * (len(L) - 1), h=sum(it["h"] for it in L) + 9 * (len(L) - 1) if lev else max(it["h"] for it in L), nr=None, major=1, tag=L[0]["tag"], net=L[0]["net"], to=0, at=[([[min(q[0] for q in b), min(q[1] for q in b), max(q[2] for q in b), max(q[3] for q in b)]], None)], pin=[s], pins=[p for it in L for p in it["pins"]], side=None, col=L, mid=[at(it) for it in L]))

    def split(self, items, rects):
        """words of parts that stand apart: every heap gets them"""
        out = []
        for it in items:
            if len(it["at"]) < 2:
                out.append(it); continue
            for i, g in enumerate(it["at"]):
                Q = [r for r in it["refs"] if r in rects and any(b[0] - .6 < rects[r][0] and rects[r][2] < b[2] + .6 and b[1] - .6 < rects[r][1] and rects[r][3] < b[3] + .6 for b in g[0])]; new = self.item(" ".join(Q), it["text"], it["major"], None if i else it["nr"]); new["at"] = [g]; new["side"] = None; out.append(new)
            if os.environ.get("TALK"):
                print("these stand apart:", [q["q"] for q in out[-len(it["at"]):]], it["text"], file=sys.stderr)
        items[:] = out

    def search(self, items, rects, rear, probes, way, ends, slot, core, room, k0, kmax):
        if self.old:
            return super().search(items, rects, rear, probes, way, ends, slot, core, room, k0, kmax)
        self.split(items, rects); self.column(items); c, B = self.c, self.b; n = len(items); cw, ch = c["w"] / 100, c["h"] / 100; A = [EDGE, TOP, W - EDGE, H - LOW]; under = max([self.size_(e)[1] + 22 for e in slot], default=0); core = self.frame or [v + sg * r for v, r, sg in zip(core, room, (-1, -1, 1, 1))]; ext = {s: [(v, 0 if self.frame else 12)] for s, v in zip("ltrb", core)}
        for b in rects.values() if not self.frame else ():
            for s, v in zip("ltrb", b):
                ext[s].append((v, 12))
        if self.frame:                                                           # only this piece of the card: of a large part its near edge is enough
            for it in items:
                it["at"] = [([[max(b[0], core[0] - 1), max(b[1], core[1] - 1), min(b[2], core[2] + 1), min(b[3], core[3] + 1)] for b in L], f) for L, f in it["at"]]
        for e in ends:
            if e.get("off"):
                x, y = e["p"]; o = e["off"]; ext["l"].append((x, 8 - o[0] + 10 * bool(e["nr"]))); ext["t"].append((y, 8 - o[1] + 10 * bool(e["nr"]))); ext["r"].append((x, 8 + o[2])); ext["b"].append((y, 8 + o[3]))
        if slot:
            ext["b"].append((ch, under + 4))
        # what stands in the way: millimetres, and points of the screen round it; what it costs to cover it with words, to cross it with a line
        O, grow, wb, wl, who = [], [], [], [], []

        def add(mm, px, b, l, r=""):
            O.append(mm); grow.append(px); wb.append(b); wl.append(l); who.append(r)
        for r, b in rects.items():
            add(b, (-4, -4, 4, 4), *((40, 9) if r in rear else (2000, 260)), r)
        for b in self.rings:
            add(b, (-5, -5, 5, 5), 400, 60)
        for b in probes:
            if b not in self.rings:
                add(b, (-3, -3, 3, 3), 120, 30)
        for _, P in way:
            for a, b in zip(P, P[1:]):
                add((min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])), (-8, -8, 8, 8), 2000, 75)
        for _, P, _ in [*self.twig, *self.thin]:
            for a, b in zip(P, P[1:]):
                add((min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])), (-4, -4, 4, 4), 90, 22)
        for e in ends:
            if e.get("off"):
                x, y = e["p"]; o = e["off"]; add((x, y, x, y), (o[0] - 5 - 8 * bool(e["nr"]), o[1] - 5 - 8 * bool(e["nr"]), o[2] + 5, o[3] + 5), 2000, 700)
        for (x, y), t, a, *_ in self.notes:
            tw = width(t, 12); add((x, y, x, y), ({"start": -4, "middle": -tw / 2 - 4, "end": -tw - 4}[a], -14, {"start": tw + 4, "middle": tw / 2 + 4, "end": 4}[a], 6), 2000, 700)
        for (x, y), _ in self.letters:
            add((x, y, x, y), (-14, -14, 14, 14), 2000, 700)
        for _, (x, y), turn in self.added:
            add((x, y, x, y), (-18, -18, 18, 18), 2000, 300)
        for m, w, h in self.inner:
            add((*m, *m), (-w / 2 - 5, -h / 2 - 5, w / 2 + 5, h / 2 + 5), 2000, 700)
        for q in self.stem.values():
            if q:
                add((q[0], q[1]) * 2, {"b": (-10, 0, 10, 19), "r": (0, -4, q[3] * k0 + 11, 16), "l": (-q[3] * k0 - 11, -4, 0, 16)}[q[2]], 2000, 200)
        for x, y, s, t, _ in self.supply.values():
            tw = width(t, 12, 600); add((x, y) * 2, {"l": (-tw - 16, -10, 2, 10), "r": (-2, -10, tw + 16, 10), "t": (-tw / 2 - 5, -27, tw / 2 + 5, 2), "b": (-tw / 2 - 5, -2, tw / 2 + 5, 27)}[s], 2000, 300)
        lit = {e["net"] for e in ends} | {q for q, _ in way}
        for q, p in B.pads[B.at["J101"]]:
            if q in lit and q != "GND" and (p[8] < 0 or p[8] == (B.last if self.sd else 0)):
                add((p[2] / 100 - p[4] / 200, p[3] / 100 - p[5] / 200, p[2] / 100 + p[4] / 200, p[3] / 100 + p[5] / 200), (-2, -2, 2, 2), 60, 12)
        for E in c["edge"]:
            for i in range(0, len(E) - 2, 2):
                a, b = (E[i] / 100, E[i + 1] / 100), (E[i + 2] / 100, E[i + 3] / 100); add((min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])), (-3, -3, 3, 3), self.rimw if math.dist(a, b) > 1.5 else 10, 3)
        for (b, _) in [f for it in items for f in it["at"] if f[1]]:
            for f in b:
                add(f, (-3, -3, 3, 3), 300, 40)
        O, grow, wb, wl = np.array(O, float), np.array(grow, float), np.array(wb, float), np.array(wl, float); mine = [np.array([0 if r and r in it["refs"] else 1 for r in who]) for it in items]; pale = np.array([[v / 100 for v in q] for r, b, *q in c["parts"] if b == self.sd and r not in rects and r != "J101"] or [[0, 0, 0, 0]])
        for i, it in enumerate(items):                                           # the frame of its own heap is no obstacle
            mine[i][[j for j in range(len(who)) if not who[j] and any(f and tuple(f) == tuple(O[j]) for _, f in it["at"])]] = 0
        kf = kmax
        for lo, hi, size in ((ext["l"], ext["r"], A[2] - A[0]), (ext["t"], ext["b"], A[3] - A[1])):
            for a, p in lo:
                for b, q in hi:
                    if b - a > .01:
                        kf = min(kf, (size - p - q) / (b - a))
        low = sorted(slot, key=lambda e: e["p"][0]); tried = []; meet = lambda a, b: (a[..., 0] < b[..., 2]) & (a[..., 2] > b[..., 0]) & (a[..., 1] < b[..., 3]) & (a[..., 3] > b[..., 1])

        def one(f, sx, sy, full=0):
            k = kf * f; lim = [(max(a + p - v * k for v, p in lo) if 0 else max(a - (v * k - p) for v, p in lo), min(b - (v * k + p) for v, p in hi)) for lo, hi, a, b in ((ext["l"], ext["r"], A[0], A[2]), (ext["t"], ext["b"], A[1], A[3]))]; t = []
            for (u, v), s, size, a, b in zip(lim, (sx, sy), (cw, ch), A[:2], A[2:]):
                t.append(u + (v - u) * s)
            tx, ty = t
            if slot:
                ty = A[3] - under - 4 - ch * k                                   # the edge with the contacts stands low
                if ty < lim[1][0] - .5:
                    return None
            blank = max(0, tx - A[0]) * 1.0 * (A[3] - A[1]) + max(0, A[2] - tx - cw * k) * (A[3] - A[1]) + max(0, ty - A[1]) * (A[2] - A[0]) + (max(0, A[3] - ty - ch * k) * (A[2] - A[0]) if not slot else 0); mid = (core[0] + core[2]) / 2 * k + tx; z = 420 * math.log(kmax / k) + 60 * blank / ((A[2] - A[0]) * (A[3] - A[1])) + .05 * abs(mid - (A[0] + A[2]) / 2)
            box = O * k + np.array([tx, ty, tx, ty]) + grow; weak = pale * k + np.array([tx, ty, tx, ty]); bw, lw = wb, wl
            if slot:
                E = []
                for e, m in zip(low, spread([(e["p"][0] * k + tx, self.size_(e)[0] + 8) for e in low], A[0] + 4, A[2] - 4)):
                    w, h = self.size_(e); E.append((min(m - w / 2, e["p"][0] * k + tx) - 8 - 8 * bool(e["nr"]), ch * k + ty, max(m + w / 2, e["p"][0] * k + tx) + 8, ch * k + ty + 24 + h))
                box = np.vstack([box, E]); bw = np.append(wb, [2000] * len(E)); lw = np.append(wl, [700] * len(E))
            got = []
            for i, it in enumerate(items):
                R, P, C, S = self.shape[k][i]; near_own = (S == "in")[:, None] * (1 - np.append(mine[i], [1] * (len(box) - len(mine[i])))); R = R + np.array([tx, ty, tx, ty]); P = P + np.array([tx, ty]); own = np.append(mine[i], [1] * (len(box) - len(mine[i]))); a = R[:, None, :]; z_ = C + 1e5 * ((R[:, 0] < A[0] + 5) | (R[:, 1] < A[1] + 3) | (R[:, 2] > A[2] - 5) | (R[:, 3] > A[3] - 3)); ok = z_ < 1e5
                if not ok.any():
                    return None
                R, P, S, z_ = R[ok], P[ok], S[ok], z_[ok]; a = R[:, None, :]; z_ = z_ + (meet(a, box[None]) * (1 - near_own[ok])) @ bw; L = np.stack([np.minimum(P[:, :-1], P[:, 1:]), np.maximum(P[:, :-1], P[:, 1:])], 2).reshape(len(P), 3, 4); L = L + np.array([-1.5, -1.5, 1.5, 1.5]); hit = meet(L[:, :, None, :], box[None, None]).any(1); z_ = z_ + hit @ (lw * own)
                area = np.clip(np.minimum(a[..., 2], weak[None, :, 2]) - np.maximum(a[..., 0], weak[None, :, 0]), 0, None) * np.clip(np.minimum(a[..., 3], weak[None, :, 3]) - np.maximum(a[..., 1], weak[None, :, 1]), 0, None); z_ = z_ + area.sum(1) * .0025; best = np.argsort(z_, kind="stable")[:KEEP]; got.append((R[best], L[best], P[best], S[best], z_[best]))
            least = z + sum(g[4][0] for g in got); return (least, z, k, tx, ty, got) if full else least
        self.shape = {}

        def try_(f, X, Y):
            if kf * f not in self.shape:
                self.shape[kf * f] = [self.shapes(it, kf * f) for it in items]
            for sx in X:
                for sy in Y if not slot else (1,):
                    if (f, sx, sy) not in seen:
                        seen.add((f, sx, sy)); q = one(f, sx, sy)
                        if q is not None:
                            tried.append((q, f, sx, sy))
        seen = set(); steps = [.96 ** i for i in range(0, 17)]
        for f in steps[::2]:
            try_(f, (.5, 0, 1), (.5, 0, 1))
        for q, f, sx, sy in sorted(tried)[:8]:
            i = steps.index(f)
            for j in (i - 1, i + 1):
                if 0 <= j < len(steps):
                    try_(steps[j], (sx,), (sy,))
            try_(f, (max(0, sx - .25), min(1, sx + .25)), (sy,))
        tried.sort(); best = None; rnd = np.random.default_rng(7); assert tried, (self.key, "nothing fits")
        for j, (q, f, sx, sy) in enumerate(tried[:60]):
            if best and q > best[0]:
                break
            _, z, k, tx, ty, got = one(f, sx, sy, 1); pair = {}
            for a in range(n):
                for b in range(a):
                    (Ra, La, *_), (Rb, Lb, *_) = got[a], got[b]; pad = np.array([-5, -4, 5, 4]); m = 2000. * meet((Ra + pad)[:, None], Rb[None]) + 300. * (meet(La[:, None, :, :], Rb[None, :, None, :]).any(2) | meet(Ra[:, None, None, :], Lb[None]).any(2)) + 90. * meet((La + np.array([-3, -3, 3, 3]))[:, None, :, None, :], Lb[None, :, None, :, :]).any((2, 3)); pair[a, b] = m; pair[b, a] = m.T
            for turn in range(10):
                I = [0] * n if turn == 0 else [int(rnd.integers(0, min(25, len(got[i][4])))) for i in range(n)]; old = None
                while I != old:
                    old = I[:]
                    for i in rnd.permutation(n):
                        v = got[i][4] + sum((pair[i, o][:, I[o]] for o in range(n) if o != i), np.zeros(len(got[i][4]))); I[i] = int(np.argmin(v))
                cost = z + sum(got[i][4][I[i]] for i in range(n)) + sum(pair[a, b][I[a], I[b]] for a in range(n) for b in range(a))
                if best is None or cost < best[0] - .01:
                    best = (cost, k, tx, ty, [(str(got[i][3][I[i]]), got[i][0][I[i]].tolist(), [tuple(q) for q in got[i][2][I[i]].tolist()], float(got[i][4][I[i]])) for i in range(n)])
        cost, k, tx, ty, at = best
        if os.environ.get("DBG"):
            box = O * k + np.array([tx, ty, tx, ty]) + grow
            for it, q in zip(items, at):
                if q[3] > 120:
                    R = q[1]; print("HIT", it["q"], [round(v) for v in R], [(who[j] or "-", round(float(wb[j])), [round(float(v)) for v in box[j]]) for j in range(len(box)) if box[j][0] < R[2] and box[j][2] > R[0] and box[j][1] < R[3] and box[j][3] > R[1] and who[j] not in it["refs"]], file=sys.stderr)
        if os.environ.get("TALK"):
            for it, q in zip(items, at):
                q[3] > 120 and print("   tight:", it["q"], f"{q[3]:.0f}", file=sys.stderr)
        return dict(cost=cost, k=k, tx=tx, ty=ty, A=A, S=None, at=at)

    # ---- the drawing
    def outside(self, items, G, pt):
        if self.old:
            return super().outside(items, G, pt)
        lines, texts, under = [], [], []
        for it, (s, R, P, z) in zip(items, G["at"]):
            if it.get("col"):
                self.bad += z > 1900; lev = s in "lr"; sg = -1 if s in "lt" else 1; (base, mid), (wall, _) = ((P[0], P[3]) if lev else (P[0][::-1], P[3][::-1])); u = mid - (it["h"] if lev else it["w"]) / 2; Q = []
                for q, m in zip(it["col"], it["mid"]):
                    t = q["h" if lev else "w"]; Q.append((pt(0, m)[1] if lev else pt(m, 0)[0], u + t / 2, q)); u += t + 9
                for (p, m, q), lane in zip(Q, stairs([(p, m) for p, m, _ in Q])):
                    bus = wall + sg * (13 + 8 * lane); L = [(base, m), (wall, m)] if abs(p - m) < 2.5 else [(base, m), (bus, m), (bus, p), (wall, p)]; L = L if lev else [(y, x) for x, y in L]; d = lead.curve(L, 4); a, b = (L[-2], L[-1]) if q["to"] > 0 else (L[1], L[0]); l = math.dist(a, b) or 1; dx, dy = (b[0] - a[0]) / l, (b[1] - a[1]) / l
                    lines.append(f'<g class="port t-{q["tag"]}" data-n="{q["net"]}"><path class="tieb" d="{d}"/><path class="tie" d="{d}"/>' + (f'<path class="ah" d="M{b[0]:.1f} {b[1]:.1f}L{b[0] - 9 * dx - 5 * dy:.1f} {b[1] - 9 * dy + 5 * dx:.1f}L{b[0] - 9 * dx + 5 * dy:.1f} {b[1] - 9 * dy - 5 * dx:.1f}z"/>' if q["to"] else "") + "</g>"); texts.append(self.words_(q, s, m, base))
                continue
            if s == "in":
                self.bad += z > 1900 and it["q"] not in (self.hand or {}); texts.append(self.words_(it, "b", (R[0] + R[2]) / 2, R[1])); continue
            P = [p for i, p in enumerate(P) if i == 0 or math.dist(p, P[i - 1]) > .1]; self.bad += z > 1900; d = lead.curve(P, 4) if len(P) > 1 else ""; tone = it.get("tag")
            if tone and d:
                u, v = (P[-2], P[-1]) if it["to"] > 0 else (P[1], P[0]); l = math.dist(u, v) or 1; dx, dy = (v[0] - u[0]) / l, (v[1] - u[1]) / l; lines.append(f'<g class="port t-{tone}" data-n="{it["net"]}"><path class="tieb" d="{d}"/><path class="tie" d="{d}"/>' + (f'<path class="ah" d="M{v[0]:.1f} {v[1]:.1f}L{v[0] - 9 * dx - 5 * dy:.1f} {v[1] - 9 * dy + 5 * dx:.1f}L{v[0] - 9 * dx + 5 * dy:.1f} {v[1] - 9 * dy - 5 * dx:.1f}z"/>' if it["to"] else "") + "</g>")
            elif d:
                x, y = P[-1]; lines.append(f'<g class="call" data-r="{it["q"]}"><path class="leadb" d="{d}"/><path class="lead" d="{d}"/><circle class="end" cx="{x:.1f}" cy="{y:.1f}" r="2.6"/></g>')
            under.append(f'<rect x="{R[0] - 4:.1f}" y="{R[1] - 2:.1f}" width="{R[2] - R[0] + 8:.1f}" height="{R[3] - R[1] + 4:.1f}" rx="5"/>' if not tone else ""); texts.append(self.words_(it, s, (R[1] + R[3]) / 2 if s in "lr" else (R[0] + R[2]) / 2, {"l": R[2], "r": R[0], "t": R[3], "b": R[1]}[s]))
        return [f'<g class="under" clip-path="url(#c-{self.key})">{"".join(under)}</g>', *lines], texts

    def runs(self, G, pt):
        return super().runs(G, pt) if self.old else [P for _, R, P, _ in G["at"]] + [[(R[0], R[1]), (R[2], R[3])] for _, R, P, _ in G["at"]]

    # ---- the sign of a part on the way: a small plate, the line runs on under it
    def signs(self, refs, W_, pt):
        out = {r: q for r, q in super().signs(refs, W_, pt).items()}; self.boxes = {}
        for r, (kind, x, y, turn, l, box) in list(out.items()):
            kind = "R" if r in self.mute and kind == "D" else kind; g = min(2.1, max(1, l / 72)) if kind == "L" else 1; b = (17 if kind != "D" else 14) * g; h = 10 * g; v = turn in (90, 270); out[r] = (kind, x, y, turn, l, [x - (h if v else b), y - (b if v else h), x + (h if v else b), y + (b if v else h)])
            if kind == "R":                                                      # a resistor is a box on the drawing and a box on the card: it needs no sign, the line ends at it
                del out[r]; self.boxes[r] = (self.rind(r, pt, v, [x - (12 if v else l / 2), y - (l / 2 if v else 12), x + (12 if v else l / 2), y + (l / 2 if v else 12)]), 0)
        for r in [r for r in self.slim if r[0] == "R" and r[:2] != "RN"]:        # a tiny one is drawn a little larger than it is
            self.slim.pop(r); s, *P = self.solid(r, pt); x, y = (s[0] + s[2]) / 2, (s[1] + s[3]) / 2; lev = abs(P[0][0] - P[1][0]) > abs(P[0][1] - P[1][1]); a, b = max(21, s[2] - s[0] if lev else s[3] - s[1]) / 2, max(11, s[3] - s[1] if lev else s[2] - s[0]) / 2; self.boxes[r] = ([x - (a if lev else b), y - (b if lev else a), x + (a if lev else b), y + (b if lev else a)], 1)
        for (n, P), (m, Q) in zip(W_, W_[1:]):                                   # a chip that changes the way: a switch
            if n != m and math.dist(P[-1], Q[0]) < 1:
                for r in refs:
                    if r[0] in "UQ" and r not in out:
                        s = self.solid(r, pt)[0]; x, y = P[-1]
                        if r not in self.mute and s[0] - 2 < x < s[2] + 2 and s[1] - 2 < y < s[3] + 2 and min(s[2] - s[0], s[3] - s[1]) > 24:
                            out[r] = ("S", x, y, 0, 30, [x - 15, y - 10, x + 15, y + 10])
        return out

    @staticmethod
    def sign(kind, x, y, turn, l, box):
        v = turn in (90, 270); big = len(kind) > 1; kind = kind[0]; h = (box[3] - box[1]) / 2 if v else (box[2] - box[0]) / 2; q = 5.6; g = 2.1 if big else max(1, min(1.45, h / 15)) if kind in "SKP" else 1
        if kind == "L":
            g = h / 17; q *= g
        d = {"L": f"M{-h} 0H{-2 * q}" + f"a{q / 2} {q * .72} 0 0 1 {q} 0" * 4 + f"H{h}", "C": f"M{-h} 0H-2.6M2.6 0H{h}M-2.6 -6.5V6.5M2.6 -6.5V6.5", "D": f"M{-h} 0H{h}M-4.8 -5.8V5.8L4.8 0zM4.8 -5.8V5.8", "S": f"M{-h} 0H{-7 * g}M{7 * g} 0H{h}M{-7 * g} 0L{5 * g} {-6 * g}", "K": f"M{-h} 0H{h}", "P": f"M{-h} 0H{-7 * g}M{7 * g} 0H{h}", "F": f"M{-h} 0H{h}M-10 -4.6H10V4.6H-10z", "R": f"M{-h} 0H-10M10 0H{h}M-10 -4.6H10V4.6H-10z"}[kind]
        return f'<g class="badge" transform="translate({x:.1f} {y:.1f}) rotate({turn})"><rect class="symp" x="{-h:.1f}" y="{-(3.4 if kind == "P" else 10) * g:.1f}" width="{2 * h:.1f}" height="{(6.8 if kind == "P" else 20) * g:.1f}" rx="4"/><path class="sym{" full" if kind == "D" else ""}" d="{d}"/>' + (f'<circle class="eye" cx="{-7 * g:.1f}" cy="0" r="{2.2 * g:.1f}"/><circle class="eye" cx="{7 * g:.1f}" cy="0" r="{2.2 * g:.1f}"/>' if kind in "SKP" else "") + (f'<path class="bridge" d="M{-10.5 * g:.1f} {2.2 * g + 3:.1f}H{10.5 * g:.1f}"/>' if kind == "P" else "") + "</g>"

    def scene(self, key, *a):
        out = super().scene(key, *a); c = self.c; k, tx, ty = self.k, self.tx, self.ty; card = "".join("M" + "L".join(f"{tx + e[i] / 100 * k:.1f} {ty + e[i + 1] / 100 * k:.1f}" for i in range(0, len(e), 2)) + "z" for e in c["edge"]); return out.replace('<clipPath id="w-', f'<clipPath id="c-{key}"><path d="{card}"/></clipPath><clipPath id="w-', 1)
