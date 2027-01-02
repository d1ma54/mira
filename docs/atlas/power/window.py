"""A place of the card in a window. Inside the window only the board: its parts, the parts of the page in full light, and the way of the current as one thick line.
All words stand outside the window, left, right, above and below it. From the words a thin dotted line runs straight to its part; what must go aside does so outside the board."""
import heapq
import math
import os
import re
import sys
from html import escape

import numpy as np

import lead
from draw import Sheet, width
from face import CODE, ROLE, arrow, badge, span
from plan import FINGERS, HUES, spread, stairs
from where import Where

W, H, TOP, LOW, GUT, EDGE = 744, 494, 34, 52, 26, 8                              # the picture, the line above it, the line below it, from the words to the window, from the window to the edge of the picture
KMAX = 30                                                                       # a part is never drawn larger: so many points for 1 mm
MINOR = 11.5
over = lambda a, b, d=0: a[0] - d < b[2] and a[2] + d > b[0] and a[1] - d < b[3] and a[3] + d > b[1]


def wrap(s, most, size):
    """words in lines not wider than that"""
    out = [""]
    for z in s.split():
        if out[-1] and width(out[-1] + " " + z, size, 400) > most:
            out.append(z)
        else:
            out[-1] = (out[-1] + " " + z).strip()
    return out


def cutout(P, R):
    """a line and a rectangle -> the pieces of the line outside it and inside it"""
    out, ins, cur, was = [], [], [], None
    for a, b in zip(P, P[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]; T = {0., 1.}
        for d, o, lo, hi in ((dx, a[0], R[0], R[2]), (dy, a[1], R[1], R[3])):
            if d:
                T |= {t for t in ((lo - o) / d, (hi - o) / d) if 0 < t < 1}
        T = sorted(T)
        for t0, t1 in zip(T, T[1:]):
            m = (t0 + t1) / 2; now = R[0] < a[0] + dx * m < R[2] and R[1] < a[1] + dy * m < R[3]; p, q = [a[0] + dx * t0, a[1] + dy * t0], [a[0] + dx * t1, a[1] + dy * t1]
            if now != was:
                cur = [p]; (ins if now else out).append(cur); was = now
            cur.append(q)
    thin = lambda L: [p for i, p in enumerate(L) if i in (0, len(L) - 1) or not (abs(L[i - 1][0] - L[i + 1][0]) < .01 or abs(L[i - 1][1] - L[i + 1][1]) < .01)]
    return [thin(L) for L in out], [thin(L) for L in ins]


class Window(Where):
    NAMES = 1                                                                   # the neighbours keep their numbers
    elsewhere = ()                                                              # what stands elsewhere on the card, for the text of the page
    def show(self, page, b):
        on = b.get("win"); b = {k: v for k, v in b.items() if k != "win"}; shift = b.pop("shift", {}); at = self.b.at; old = {at[r]: (self.c["parts"][at[r]], self.b.pads[at[r]]) for r in shift}
        for r, q in shift.items():
            self.carry(r, *q)
        try:
            return self.window(sheet=page["sch"], **b) if on else super().show(page, b)
        finally:
            for i, (q, P) in old.items():
                self.c["parts"][i], self.b.pads[i] = q, P

    def carry(self, r, x, y, turn=0):
        """a part of the other side, for this picture only, drawn with its middle at x, y, turned by quarters: its true place is under a chip. The legend says so"""
        i = self.b.at[r]; q = self.c["parts"][i]; P = self.b.pads[i]; one = next(p for _, p in self.b.pads[self.b.at["J101"]] if str(p[1]) == "1"); X, Y = x * 100 + one[2] - 350, y * 100 + one[3] - 3745; cx, cy = (q[2] + q[4]) / 2, (q[3] + q[5]) / 2
        go = lambda u, v: [(u, v), (-v, u), (-u, -v), (v, -u)][turn]; a, b = go(q[2] - cx, q[3] - cy), go(q[4] - cx, q[5] - cy); self.c["parts"][i] = [*q[:2], X + min(a[0], b[0]), Y + min(a[1], b[1]), X + max(a[0], b[0]), Y + max(a[1], b[1]), *q[6:]]
        self.b.pads[i] = [(n, [p[0], p[1], X + go(p[2] - cx, p[3] - cy)[0], Y + go(p[2] - cx, p[3] - cy)[1], *((p[5], p[4]) if turn % 2 else (p[4], p[5])), *p[6:]]) for n, p in P]

    def window(self, key, sheet, face, say, title="", num=None, way=(), marks=(), beside=None, back=None, hide="", flags=(), side=None, legend=None, still=(), sky=0, room=(0, 0, 0, 0), small=1, kmax=KMAX, more=(), inner=(), thin=(), bare="", also="", rails=(), frame=None, old=0, gut=GUT, reach=3, point=None, rimw=45, notes=(), caps=0, plain="", skin="", tiles=(), shut="", low=0, thru=(), pins=None, jog=15, letters=(), signs_=(), mute="", cells=(), volts="", tall=0, told="", arr=(), darts=0, gnds=(), nostem="", leads=(), hand=None, dots=(), splits=(), blank="", firm="", sense=(), tips="", twin="", short=0, lay=0, **_):
        """the same words as for Where.picture. beside, back: parts that are not on the way, here or on the other side: their words are small. hide: parts of the page that only show when they happen to stand in the window.
        The picture shows the way and the parts that matter; the small ones around them stay pale: the drawing of the page tells about them"""
        self.aside = [] if old else [(q, t, 0) for q, t in (beside or {}).items()] + [(q, t, 1) for q, t in (back or {}).items()]
        if not old:
            hide += "".join(" " + q for q in beside or ()); beside = back = None
        c, B, num, beside, back = self.c, self.b, num or {}, beside or {}, back or {}; part = lambda r: c["parts"][B.at[r]]; mine = [r for r in [*sheet.refs, *(r for q in say for r in q.split() if r not in sheet.refs)] if r != "J101"]; self.tone = sheet.tone; self.bad = 0; self.sd = face; self.frame, self.old, self.gut = frame, old, gut; self.back = back; self.key = key; self.rimw = rimw; self.tall = tall; self.say_ = told.split(); self.blank = blank.split(); self.firm = firm.split(); self.splits = splits; self.darts = darts; self.drawn = bool(rails); self.nostem = [*nostem.split(), *(q.partition(">")[0] for q in volts.split())]; self.twin = twin.split(); self.short = short; self.lay = lay; self.caps = caps; self.shut = shut.split(); self.low_ = low; self.jog = jog; self.thru = thru; self.named = pins or {}; self.free = [t for p, _, t in more if not p]
        mm = lambda r: [f(v) / 100 for f, v in ((min, [part(r)[2]] + [p[2] - p[4] / 2 for _, p in B.pads[B.at[r]]]), (min, [part(r)[3]] + [p[3] - p[5] / 2 for _, p in B.pads[B.at[r]]]), (max, [part(r)[4]] + [p[2] + p[4] / 2 for _, p in B.pads[B.at[r]]]), (max, [part(r)[5]] + [p[3] + p[5] / 2 for _, p in B.pads[B.at[r]]]))]; self.box = {r: mm(r) for r in mine}
        here = [r for r in mine if part(r)[1] == face]; away = hide.split(); refs = [r for r in here if r not in away and r[:2] != "TP"]; probes = [r for r in here if r[:2] == "TP" and r not in away]; self.rings = [self.box[r] for r in probes]
        self.laid = [not isinstance(q[1], list) for q in way]; self.deep = [isinstance(q[0], str) and q[0][0] == "~" or q[0] == "GND" for q in way]; jack = B.pads[B.at["J101"]]; ox, oy = next((p[2] / 100 - 3.5, p[3] / 100 - 37.45) for _, p in jack if str(p[1]) == "1"); way = [(q[0].lstrip("~="), [(x + ox, y + oy) for x, y in q[1]]) if isinstance(q[1], list) else B.track(*q) for q in way]; at = lambda q: next(p[2:4] for _, p in B.pads[B.at[q.rsplit(".", 1)[0]]] if str(p[1]) == q.rsplit(".", 1)[1])
        tip = lambda x, y, n: (min([p[2] / 100 for z, p in jack if z == n and (p[8] < 0 or p[8] == (B.last if face else 0))] or [x + ox], key=lambda v: abs(v - x - ox)) if y > FINGERS else x + ox, y + oy)                # a contact is met in its middle
        ends = [dict(p=tuple(v / 100 for v in at(m[0])) if isinstance(m[0], str) else tip(*m[0], m[2]), words=m[1], net=m[2], nr=m[3] if len(m) > 3 else None, to=m[4] if len(m) > 4 else 0, sub=m[5] if len(m) > 5 else "", big=len(m) < 6, point=(point or {}).get(m[1]) or next((v for q, v in (point or {}).items() if not isinstance(q, (str, int)) and not isinstance(m[0], str) and math.dist(q, m[0]) < .5), None)) for m in marks]
        # what stands in the window: the parts of the page, the way, and what stands close to them on the other side
        rails = [(n, [(x + ox, y + oy) for x, y in P]) for n, P in rails]; self.thin = [(*B.track(*q), 0) for q in thin] + [(n, P, 0) for n, P in rails]; must = [r for q in say for r in q.split() if part(r)[1] != face]
        pts = [q for r in [*refs, *must] for q in ((self.box[r][0], self.box[r][1]), (self.box[r][2], self.box[r][3]))] + [q for _, P in way for q in P] + [q for _, P, _ in self.thin for q in P] + [e["p"] for e in ends]; core = [min(x for x, _ in pts), min(y for _, y in pts), max(x for x, _ in pts), max(y for _, y in pts)]
        over_ = [r for q in [*say, *beside] for r in q.split() if part(r)[1] != face]; behind = [r for r in [*(r for q in back for r in q.split()), *over_] if part(r)[1] != face and core[0] - reach < (self.box[r][0] + self.box[r][2]) / 2 < core[2] + reach and core[1] - 3 < (self.box[r][1] + self.box[r][3]) / 2 < core[3] + 3]; lost = [r for q in back for r in q.split() if r not in behind]
        for q, t in back.items():                                                # what stands too far away is named below the picture
            R = [r for r in q.split() if r in lost]
            if R and t:
                x, y = (sum((self.box[r][i] + self.box[r][i + 2]) / 2 for r in R) / len(R) for i in (0, 1)); far = {"левее": core[0] - x, "правее": x - core[2], "выше": core[1] - y, "ниже": y - core[3]}; more = [*more, (max(far, key=far.get).capitalize() + (", с лицевой стороны" if face else ", на обороте"), " ".join(R), t)]
        tags = {q.rsplit(".", 1)[0] for p, *_ in flags for q in p.split()}; self.twig = self.twigs([*way, *rails], [r for r in [*refs, *behind, *(probes if old else ())] if r not in bare.split() and (r[0] not in "UQ" or r in also.split())], sheet, face, core); self.live = {r for r in probes for n, _ in B.pads[B.at[r]] if n != "GND" and n in {m for m, _ in way}} if not old else set(); self.ringed = [q for q in self.twigs(way, [r for r in probes if r in self.live and r not in bare.split()], sheet, face, core) if sum(math.dist(u, v) for u, v in zip(q[1], q[1][1:])) < 5.5] if self.live else []
        items = [self.item(q, t, 1, num.get(q.split()[0])) for q, t in say.items()] + ([self.item(q, t, 0) for q, t in beside.items()] + [self.item(" ".join(r for r in q.split() if r in behind), t, 0) for q, t in back.items() if t and any(r in behind for r in q.split())] if small else [])
        for pins, words, sub in flags:
            L = [(q.rsplit(".", 1)[0], next((n, p) for n, p in B.pads[B.at[q.rsplit(".", 1)[0]]] if str(p[1]) == q.rsplit(".", 1)[1])) for q in pins.split()]; items.append(self.flagged(L, words, sub))
        self.tagged = {q: self.tone(next(n for n, p in B.pads[B.at[q.rsplit(".", 1)[0]]] if str(p[1]) == q.rsplit(".", 1)[1])) for p, *_ in [*flags, *inner] for q in p.split()}
        for it in items:
            it["side"] = (side or {}).get(it["q"])
        rects = {r: self.box[r] for r in [*refs, *behind]}; frames = []
        for it in items:
            it["at"] = it.get("at") or self.targets(it, rects, frames)
        self.notes = [((x + ox, y + oy), t, a, *z) for x, y, t, a, *z in notes]; self.letters = [((x + ox, y + oy), t) for x, y, t in letters]; self.arr = [(x + ox, y + oy, d) for x, y, d in arr]; self.gnds = [(x + ox, y + oy, s) for x, y, s in gnds]; self.leads = [(x + ox, y + oy, u + ox, v + oy) for x, y, u, v in leads]; self.added = [(kind, (x + ox, y + oy), turn) for kind, x, y, turn in signs_]; self.mute = mute.split(); self.volts = volts.split(); self.cells = [(x + ox, y + oy, w, h) for x, y, w, h in cells]; self.inner = [(m, w, h) for m, w, h, *_ in self.pinned(inner)]; self.empty = any("DNP" in Sheet.lib.part[r][1] for r in refs)
        self.ends = tips.split(); self.plain = plain.split(); self.skin = skin.split(); self.tiles = [(x + ox, y + oy, *z) for x, y, *z in tiles]; self.sense = [(t, n, [(x + ox, y + oy) for x, y in P]) for t, n, P in sense]; self.dots = [(x + ox, y + oy, n) for x, y, n in dots]; self.hand = {q: (x + ox, y + oy, s, [(u + ox, v + oy) for u, v in L]) for q, (x, y, s, *L) in (hand or {}).items()}
        # how large, and on which side each word stands
        slot = [e for e in ends if e["p"][1] > FINGERS]; free = [e for e in ends if e not in slot]; best = None; k = 12; calm = [self.box[r] for r in [*probes, *(r for r in here if r in away)]]
        for turn in range(3):
            self.hang(free, way, rects, k, sky, calm); self.supply = {}; self.stem = {} if old or not (way or rails) else self.stems([r for it in items if it["major"] and not it.get("tag") for r in it["refs"] if r in refs], rects, way, ends, k)
            got = self.search(items, rects, behind, calm, way, ends, slot, core, room, k, kmax)
            if best is None or got["cost"] < best["cost"] - 1:
                best = got; best["off"] = [e.get("off") for e in ends]; best["stem"] = self.stem, self.supply
            if abs(got["k"] - k) < .2:
                break
            k = got["k"]
        for e, o in zip(ends, best["off"]):
            e["off"] = o
        self.stem, self.supply = best["stem"]
        for it in items:                                                         # parts in a row: the same sign at every one
            own = [q for q in self.stem if q[0] in it["refs"]]
            if len(it["refs"]) > 2 and any(self.stem[q] is None for q in own):
                self.stem.update({q: None for q in own})
        if os.environ.get("TALK"):
            print(key, f"k {best['k']:.1f} cost {best['cost']:.0f}", {it["q"]: s for it, s in zip(items, best["S"] or ())}, file=sys.stderr)
        return self.scene(key, face, sheet, title, refs, probes, behind, away, mine, items, way, ends, slot, legend or {}, still, best, more, inner)

    # ---- the words
    def item(self, q, words, major, nr=None):
        """the words of some parts -> lines of runs (text, class, size, weight), width, height"""
        refs = q.split(); text = words
        if major:
            L = [[(z, "role", ROLE, 600)] for z in words.split("|")] + [[(self.tag(q) + (" · на обороте" if self.lay and q in self.twin else ""), "code", CODE, 400)]]; n = max(width(r[0][0], ROLE if i < len(L) - 1 else CODE, 600 if i < len(L) - 1 else 400) + (22 if i == 0 and nr else 0) for i, r in enumerate(L)); return dict(q=q, refs=refs, lines=L, w=n + 2, h=16 * (len(L) - 1) + 14, nr=nr, major=1, text=text)
        name = span(refs); words = words.replace("|", " "); one = width(name, MINOR, 600) + 5 + width(words, MINOR, 400)
        L = [[(name, "ref", MINOR, 600), (words, "code", MINOR, 400)]] if one < 120 else [[(name, "ref", MINOR, 600)]] + [[(z, "code", MINOR, 400)] for z in wrap(words, 124, MINOR)]
        return dict(q=q, refs=refs, lines=L, w=max(sum(width(t, s, b) for t, _, s, b in r) + 5 * (len(r) - 1) for r in L) + 2, h=14 * len(L), nr=None, major=0, text=text)

    def flagged(self, L, words, sub):
        """a name in a frame outside the window, tied to one or more pins"""
        to = {"<": 1, ">": -1, "=": 0}[words[0]]; t = words[1:].split("|"); z = sub.split("|") if sub else []; P = [p for _, (_, p) in L]; r = L[0][0]; b = self.box[r]; one = [min(p[2] - p[4] / 2 for p in P) / 100, min(p[3] - p[5] / 2 for p in P) / 100, max(p[2] + p[4] / 2 for p in P) / 100, max(p[3] + p[5] / 2 for p in P) / 100]
        d = {"l": one[0] - b[0], "r": b[2] - one[2], "t": one[1] - b[1], "b": b[3] - one[3]}; out = [s for s in d if d[s] < min(d.values()) + .05]
        return dict(q=f"{r}.{P[0][1]}", refs=[r], lines=[[(x, "flag", 12.5, 600)] for x in t] + [[(x, "low", 11.5, 400)] for x in z], w=max([width(x, 12.5, 600) for x in t] + [width(x, 11.5, 400) for x in z]) + 18, h=16 * len(t) + 9 + 13 * len(z), nr=None, major=1, tag=self.tone(L[0][1][0]), net=L[0][1][0], to=to, at=[([one], None)], pin=out, pins=P)

    def pinned(self, inner, pt=None):
        """inner: (pins, words, small words, so many mm to the right and down from them) -> names that stand on the board: middle, width, height, pins, words, small words"""
        B = self.b
        for pins, words, sub, dx, dy in inner:
            L = [next((n, p) for n, p in B.pads[B.at[q.rsplit(".", 1)[0]]] if str(p[1]) == q.rsplit(".", 1)[1]) for q in pins.split()]; t = words.split("|"); z = sub.split("|") if sub else []; m = (sum(p[2] for _, p in L) / len(L) / 100 + dx, sum(p[3] for _, p in L) / len(L) / 100 + dy)
            yield pt(*m) if pt else m, max([width(x, 12.5, 600) for x in t] + [width(x, 11.5, 400) for x in z]) + 18, 16 * len(t) + 9 + 13 * len(z), L, t, z

    def targets(self, it, rects, frames):
        """where the lines of these words end: a frame round parts that stand together, else one part of every heap of them -> [(rectangles in mm to choose from, frame or None)]"""
        R = [r for r in it["refs"] if r in rects]; box = lambda Q, m=0: [min(rects[r][0] for r in Q) - m, min(rects[r][1] for r in Q) - m, max(rects[r][2] for r in Q) + m, max(rects[r][3] for r in Q) + m]; size = sum((rects[r][2] - rects[r][0]) * (rects[r][3] - rects[r][1]) for r in R)
        if len(R) > 1:
            for m in (.34, .22, .12):
                b = box(R, m)
                if (b[2] - b[0]) * (b[3] - b[1]) < 4.5 * size and not any(r not in R and over(b, rects[r]) for r in rects) and not any(over(b, f) for f in frames):
                    frames.append(b); return [([b], b)]
        out, left = [], R[:]
        while left:
            row = [left.pop(0)]
            for a in row:
                for b in [b for b in left if over(rects[a], rects[b], 1.1)]:
                    left.remove(b); row.append(b)
            b = box(row, .2); alone = len(row) > 1 and not any(r not in row and over(b, rects[r]) for r in rects) and not any(over(b, f) for f in frames); frames += [b] * alone; out.append(([b] if alone else [box([r]) for r in row], b if alone else None))
        return out

    @staticmethod
    def lanes(Q):
        """Q: [(middle of the words, [where its lines end])] -> how far from the window each line goes aside: lines that share a height never share a lane, and as few as possible cross"""
        n = len(Q); span_ = [(min([m, *T]), max([m, *T])) for m, T in Q]; out = [0] * n; I = [i for i, (m, T) in enumerate(Q) if any(abs(t - m) > 2.5 for t in T)]; into = lambda v, s: s[0] + 1 < v < s[1] - 1; cost = {(i, j): into(Q[i][0], span_[j]) + sum(into(t, span_[i]) for t in Q[j][1]) for i in I for j in I if i != j}
        best = {0: (0, [])}                                                      # the order from the window to the words: the best one for every set of them
        for size in range(len(I)):
            new = {}
            for got, (z, L) in best.items():
                for b, j in enumerate(I):
                    if not got >> b & 1:
                        q = z + sum(cost[i, j] for i in L); key = got | 1 << b
                        if key not in new or q < new[key][0]:
                            new[key] = (q, [*L, j])
            best = new
        order = next(iter(best.values()))[1]
        for a, j in enumerate(order):
            out[j] = max([out[i] + 1 for i in order[:a] if span_[i][0] - 5 < span_[j][1] and span_[j][0] < span_[i][1] + 5], default=0)
        return out

    def twigs(self, way, refs, sheet, face, core, cell=.1, turn=14):
        """from the way of the current to the pads of the named parts beside it, along the copper of the same net on any layer -> [(net, [(x mm, y mm), …], 1 when most of it is not on this side)]"""
        c, B, top, out = self.c, self.b, self.last if face else 0, []; x0, y0, x1, y1 = core[0] - 5, core[1] - 5, core[2] + 5, core[3] + 5; nx, ny = int((x1 - x0) / cell) + 1, int((y1 - y0) / cell) + 1; gx, gy = x0 + np.arange(nx) * cell, y0 + np.arange(ny) * cell; at = lambda x, y: (int(round((x - x0) / cell)), int(round((y - y0) / cell)))
        for n in dict.fromkeys(n for n, _ in way):
            pads = [(r, p) for r in refs for q, p in B.pads[B.at[r]] if q == n and (f"{r}.{p[1]}" in sheet.pin or r[:2] == "TP")]; W = [list(P) for q, P in way if q == n]
            near = lambda p, P: any(min(a[0], b[0]) < (p[2] + p[4] / 2) / 100 and max(a[0], b[0]) > (p[2] - p[4] / 2) / 100 and min(a[1], b[1]) < (p[3] + p[5] / 2) / 100 and max(a[1], b[1]) > (p[3] - p[5] / 2) / 100 for a, b in zip(P, P[1:])); pads = [(r, p) for r, p in pads if not any(near(p, P) for P in W)]
            if n == "GND" or not pads:
                continue
            m = B.net(n); G = np.zeros((2, ny, nx), bool)
            for l, *R in c["areas"].get(m, []):
                E = [(np.array(r, float).reshape(-1, 2) / 100) for r in R]; a = np.concatenate(E); b = np.concatenate([np.roll(r, -1, 0) for r in E])
                for j, y in enumerate(gy):
                    up = (a[:, 1] > y) != (b[:, 1] > y)
                    if up.any():
                        xs = np.sort((b[up, 0] - a[up, 0]) * (y - a[up, 1]) / (b[up, 1] - a[up, 1]) + a[up, 0])
                        for u, v in zip(xs[::2], xs[1::2]):
                            G[int(l != top), j, max(0, math.ceil((u - x0) / cell)):max(0, math.floor((v - x0) / cell) + 1)] = 1
            XX, YY = np.meshgrid(gx, gy)
            for q in c["tracks"].get(m, []):
                L = np.array(q[-1], float).reshape(-1, 2) / 100
                for a, b in zip(L, L[1:]):
                    d = b - a; t = np.clip(((XX - a[0]) * d[0] + (YY - a[1]) * d[1]) / max(d @ d, 1e-9), 0, 1); G[int(q[0] != top)] |= np.hypot(XX - a[0] - t * d[0], YY - a[1] - t * d[1]) < q[1] / 200 + .06
            for i in B.at.values():
                for q, p in B.pads[i]:
                    if q == n:
                        G[int(not (p[8] < 0 or p[8] == top))] |= (abs(XX - p[2] / 100) < p[4] / 200 + .06) & (abs(YY - p[3] / 100) < p[5] / 200 + .06)
            any_ = G[0] | G[1]; goal = {}
            for P in W:
                for a, b in zip(P, P[1:]):
                    for f in np.linspace(0, 1, max(2, int(math.dist(a, b) / cell) + 1)):
                        q = (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f); goal[at(*q)] = q
            far = lambda p: min(math.dist((p[2] / 100, p[3] / 100), q) for q in goal.values())
            for r, p in sorted(pads, key=lambda q: far(q[1])):
                if any(near(p, P) for q, P, _ in out if q == n) or far(p) > 16:
                    continue
                s = at(p[2] / 100, p[3] / 100); H = [(0., 0, s, -1)]; D = {}; back = {}; end = None; k = 0
                while H:
                    z, _, (i, j), d = heapq.heappop(H)
                    if (i, j, d) in D and D[i, j, d] < z:
                        continue
                    if (i, j) in goal and k:
                        end = (i, j, d); break
                    for e, (u, v) in enumerate(((1, 0), (0, 1), (-1, 0), (0, -1))):
                        a, b = i + u, j + v
                        if 0 <= a < nx and 0 <= b < ny and any_[b, a] and (d < 0 or (e - d) % 4 != 2):
                            w = z + (1 if G[0][b, a] else 1.35) + turn * (d >= 0 and e != d)
                            if w < D.get((a, b, e), 1e9):
                                D[a, b, e] = w; back[a, b, e] = (i, j, d); k += 1; heapq.heappush(H, (w, k, (a, b), e))
                    if z > 260:
                        break
                if not end:
                    if os.environ.get("TALK"):
                        print("no copper to", f"{r}.{p[1]}", file=sys.stderr)
                    continue
                L = [end]
                while L[-1] in back:
                    L.append(back[L[-1]])
                inside = sum(not G[0][j, i] for i, j, _ in L) > len(L) * .5; C = [L[0]] + [b for a, b, e in zip(L, L[1:], L[2:]) if (a[0] - b[0], a[1] - b[1]) != (b[0] - e[0], b[1] - e[1])] + [L[-1]]; Q = [[x0 + i * cell, y0 + j * cell] for i, j, _ in C]; g = goal[end[:2]]; z = (p[2] / 100, p[3] / 100)
                if len(Q) > 1:                                                   # the two ends stand exactly on the way and on the pad
                    for q, o, h in ((Q[0], Q[1], g), (Q[-1], Q[-2], z)):
                        i = 0 if abs(q[0] - o[0]) < 1e-6 else 1
                        if len(Q) > 2:
                            o[i] = h[i]
                        q[0], q[1] = h
                    if len(Q) == 2:
                        i = 0 if abs(C[0][0] - C[1][0]) < 1 else 1; Q[0][i] = z[i]
                    P = [tuple(q) for q in Q]; b = (p[2] / 100 - p[4] / 200, p[3] / 100 - p[5] / 200, p[2] / 100 + p[4] / 200, p[3] / 100 + p[5] / 200); cut = []
                    for u, v in zip(P, P[1:]):
                        l = math.dist(u, v); t = next((t for t in np.arange(0, l + .05, .05) if b[0] < u[0] + (v[0] - u[0]) * t / l < b[2] and b[1] < u[1] + (v[1] - u[1]) * t / l < b[3]), None); cut.append(u)
                        if t is not None:
                            t = min(1, (t + .12) / l); cut.append((u[0] + (v[0] - u[0]) * t, u[1] + (v[1] - u[1]) * t)); break
                    P = cut if len(cut) > 1 else P; l = sum(math.dist(u, v) for u, v in zip(P, P[1:]))
                    if l > 13 or len(P) > 5 or l < .1:
                        continue
                    out.append((n, P, int(inside)))
                    for a, b in zip(P, P[1:]):
                        for f in np.linspace(0, 1, max(2, int(math.dist(a, b) / cell) + 1)):
                            q = (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f); goal.setdefault(at(*q), q)
        return out

    # ---- the flags at the ends of the way
    def size_(self, e):
        t = e["words"].split("|"); z = e["sub"].split("|") if e["sub"] else []; return max([width(x, 14 if e["big"] else 12.5) for x in t] + [width(x, 11.5, 400) for x in z]) + 18, (18 if e["big"] else 16) * len(t) + 9 + 13 * len(z)

    def hang(self, free, way, rects, k, sky, probes):
        """a flag stands at the end of its way, where it covers nothing: its rectangle from the end, in points of the screen, and the bend before it"""
        K = lambda b: [v * k for v in b]; busy = [K(b) for b in rects.values()]; rings = [K(b) for b in probes]; W_ = [[(x * k, y * k) for x, y in P] for _, P in way]; done = []
        for e in free:
            p = tuple(v * k for v in e["p"]); tw, th = self.size_(e); near = [(a, b) for P in W_ for a, b in ((P[0], P[1]), (P[-1], P[-2])) if math.dist(a, p) < .5 * k]
            if e["p"][1] < 1.4 and sky:                                          # above the card
                R = [p[0] - tw / 2, -11 - th, p[0] + tw / 2, -11]; e["off"] = [R[0] - p[0], R[1] - p[1], R[2] - p[0], R[3] - p[1]]; e["bend"] = (0, -1); done.append(R); continue
            a, b = near[0] if near else (p, (p[0] + 1, p[1])); e["mid"] = not near; u, v = ((1 if a[0] > b[0] else -1), 0) if abs(a[0] - b[0]) >= abs(a[1] - b[1]) else (0, 1 if a[1] > b[1] else -1); best = None
            for (x, y), z0 in ([(e["point"][:2], 30)] if e["point"] else [((u, v), 0), ((v, u), 30), ((-v, -u), 30)]):
                for m in (e["point"] or ())[2:] or (0, -.3, .3):
                    for far in ((2, 14) if near else (18, 26)):
                        g = far + 12 * (z0 > 0); R = [p[0] + (x * (tw / 2 + g) if x else m * tw) - tw / 2, p[1] + (y * (th / 2 + g) if y else m * th) - th / 2]; R += [R[0] + tw, R[1] + th]; z = z0 + 40 * abs(m) + .6 * far + sum(60 + .3 * max(0, min(o[2], R[2]) - max(o[0], R[0])) * max(0, min(o[3], R[3]) - max(o[1], R[1])) / 10 for o in busy + done if over(o, R, 4)) + 45 * sum(over(o, R, 2) for o in rings) + sum(150 for P in W_ for s, t in zip(P, P[1:]) if (s, t) not in ((a, b), (b, a)) and (near or min(s[0], t[0]) - 1 > p[0] or max(s[0], t[0]) + 1 < p[0] or min(s[1], t[1]) - 1 > p[1] or max(s[1], t[1]) + 1 < p[1]) and over((min(s[0], t[0]), min(s[1], t[1]), max(s[0], t[0]), max(s[1], t[1])), R, 6))
                        if best is None or z < best[0]:
                            best = (z, R, (x, y))
            R = best[1]; e["off"] = [R[0] - p[0], R[1] - p[1], R[2] - p[0], R[3] - p[1]]; e["bend"] = best[2]; done.append(R)

    # ---- the place of everything
    def fit(self, A, ext):
        """the largest scale for this window. ext: for every side [(mm, points of the screen beyond it)] -> scale, the shift of the card"""
        k = self.kmax; c = self.c
        for lo, hi, room in ((ext["l"], ext["r"], A[2] - A[0]), (ext["t"], ext["b"], A[3] - A[1])):
            for a, p in lo:
                for b, q in hi:
                    if b - a > .01:
                        k = min(k, (room - p - q) / (b - a))
        if k < 3:
            return None
        out = []
        for lo, hi, a, b, size, rim in ((ext["l"], ext["r"], A[0], A[2], c["w"] / 100, 12), (ext["t"], ext["b"], A[1], A[3], c["h"] / 100, 12)):
            u, v = min(x * k - p for x, p in lo), max(x * k + p for x, p in hi); t = a + (b - a - (v - u)) / 2 - u
            if t > a + 1:                                                        # nothing empty beside the card
                t = max(min(t, a), a - u) if a - u < a + 1 else max(a - u, min(t, a + rim))
            if t + size * k < b - 1:
                t = min(max(t, b - size * k), b - v) if b - v > b - size * k - 1 else min(b - v, max(t, b - rim - size * k))
            out.append(t)
        return k, *out

    def search(self, items, rects, rear, probes, way, ends, slot, core, room, k0, kmax):
        self.kmax = kmax; n = len(items); pad = 9; under = max([self.size_(e)[1] + 22 for e in slot], default=0); ext = dict(l=[(core[0] - room[0], pad)], t=[(core[1] - room[1], pad)], r=[(core[2] + room[2], pad)], b=[(core[3] + room[3], pad)])
        for it in items:
            for b in (b for L, _ in it["at"] for b in L):
                ext["l"].append((b[0], pad)); ext["t"].append((b[1], pad)); ext["r"].append((b[2], pad)); ext["b"].append((b[3], pad))
        for e in ends:
            if e.get("off"):
                x, y = e["p"]; o = e["off"]; ext["l"].append((x, 10 - o[0])); ext["t"].append((y, 10 - o[1])); ext["r"].append((x, 10 + o[2])); ext["b"].append((y, 10 + o[3]))
        if slot:
            ext["b"].append((self.c["h"] / 100, under + 6))
        flags = [[e["p"][0] + (e["off"][0] - 10 * bool(e["nr"])) / k0, e["p"][1] + (e["off"][1] - 10 * bool(e["nr"])) / k0, e["p"][0] + e["off"][2] / k0, e["p"][1] + e["off"][3] / k0] for e in ends if e.get("off")]; low = sorted(slot, key=lambda e: e["p"][0]); hc = self.c["h"] / 100
        for e, m in zip(low, spread([(e["p"][0] * k0, self.size_(e)[0] + 8) for e in low], -1e5, 1e5)):
            tw, th = self.size_(e); flags.append([min(m / k0 - tw / 2 / k0, e["p"][0] - 5 / k0), hc, max(m / k0 + tw / 2 / k0, e["p"][0] + 5 / k0), hc + (20 + th) / k0])
        flags += [[m[0] - w / 2 / k0, m[1] - h / 2 / k0, m[0] + w / 2 / k0, m[1] + h / 2 / k0] for m, w, h in self.inner]
        segs = [(min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])) for _, P in way for a, b in zip(P, P[1:])]; stops = [(list(b), 90 if r not in rear else 25, r) for r, b in rects.items()] + [([(b[0] + b[2]) / 2 - width(r, 12) / 2 / k0, (b[1] + b[3]) / 2 - 7 / k0, (b[0] + b[2]) / 2 + width(r, 12) / 2 / k0, (b[1] + b[3]) / 2 + 7 / k0], 50, None if r not in rear else r) for r, b in rects.items() if r not in rear] + [([b[0] - .3, b[1] - .3, b[2] + .3, b[3] + .3], 110, None) for b in probes] + [(f, 700, None) for f in flags] + [(s, 30, None) for s in segs]
        hull = [min(x for x, _ in ext["l"]) - 4, min(y for y, _ in ext["t"]) - 4, max(x for x, _ in ext["r"]) + 4, max(y for y, _ in ext["b"]) + 4]

        def reach(it, group, s):
            """the best straight line from one of these rectangles to this side of the window; a part shut in from all sides is met from above or from below: the line runs in the gap beside it
            -> cost, its coordinate in mm, the rectangle, in the gap or not"""
            lev = s in "lr"; best = (1e9,)
            for b, t, mid, gap in [(b, t, (lo + hi) / 2, gap) for b in group for lo, hi in [(b[1], b[3]) if lev else (b[0], b[2])] for t, gap in [((lo + hi) / 2 + f * (hi - lo), 0) for f in (0, -.28, .28, -.42, .42, *(() if not it.get("tag") else (-.5, .5)))] + [(v, 1) for d in (.35, .55, .8) for v in (lo - d, hi + d) if not it.get("tag")]]:
                u = (b[0] + b[2]) / 2 if lev else (b[1] + b[3]) / 2; a, z = {"l": (hull[0], u if gap else b[0]), "r": (u if gap else b[2], hull[2]), "t": (hull[1], u if gap else b[1]), "b": (u if gap else b[3], hull[3])}[s]; c = 5 * (t != mid) + .09 * k0 * max(0, z - a) + 42 * gap
                for o, much, r in stops:
                    if r in it["refs"] and not it.get("tag") or much == 50 and o[0] >= b[0] and o[2] <= b[2] and o[1] >= b[1] and o[3] <= b[3]:
                        continue
                    q = o if lev else (o[1], o[0], o[3], o[2])
                    if q[1] - (2 if it.get("tag") else 3) / k0 < t < q[3] + (2 if it.get("tag") else 3) / k0 and min(z, q[2]) - max(a, q[0]) > (-.01 if much == 30 else .05):
                        c += much + .25 * k0 * max(0, min(z, q[2]) - max(a, q[0])) if much != 30 or q[3] - q[1] < .05 or z - a > .3 else 0
                if c < best[0]:
                    best = (c, t, b, gap)
            return best
        R = [{s: [reach(it, L, s) for L, _ in it["at"]] for s in "lrtb"} for it in items]; want = [it["side"] for it in items]; far = [{s: sum(q[0] for q in R[i][s]) + 26 * (len(R[i][s]) - 1) + (4000 if want[i] and s not in want[i] else 0) + (200 if items[i].get("pin") and s not in items[i]["pin"] else 0) + (14 if s in "tb" else 0) for s in "lrtb"} for i in range(n)]; cw = self.c["w"] / 100

        def place(S, full=0):
            I = {s: [i for i in range(n) if S[i] == s] for s in "lrtb"}; wide = lambda s: max((items[i]["w"] for i in I[s]), default=0); tall = lambda s: max((items[i]["h"] for i in I[s]), default=0)
            A = [EDGE + (wide("l") + self.gut if I["l"] else 0), TOP + (tall("t") + self.gut - 6 if I["t"] else 0), W - EDGE - (wide("r") + self.gut if I["r"] else 0), H - LOW - (tall("b") + self.gut - 6 if I["b"] else 0)]; z = sum(far[i][S[i]] for i in range(n))
            if A[2] - A[0] < 190 or A[3] - A[1] < 120:
                return dict(cost=1e6)
            f = self.fit(A, ext)
            if not f:
                return dict(cost=1e6)
            k, tx, ty = f; z += 330 * math.log(kmax / k); M = [0] * n; T = [None] * n
            for s in "lrtb":
                lev = s in "lr"; t0 = ty if lev else tx
                for i in I[s]:
                    T[i] = [q[1] * k + t0 for q in R[i][s]]
                L = sorted(I[s], key=lambda i: sum(T[i]) / len(T[i])); Q = [(sum(T[i]) / len(T[i]), items[i]["h"] + (11 if items[i]["major"] and not self.tall else 7) if lev else items[i]["w"] + 16) for i in L]; a, b = ((TOP + 4, H - LOW) if self.tall else (A[1], A[3])) if lev else (A[0], A[2]) if self.tall else (EDGE, W - EDGE)
                if not L:
                    continue
                z += 9 * max(0, sum(q for _, q in Q) - (b - a)); m = spread(Q, a, b)
                for i, v in zip(L, m):
                    M[i] = v; d = min(abs(v - t) for t in T[i]); z += .16 * d + (7 if d > 3 else 0)
                ts = sorted((t, i) for i in L for t in T[i]); z += sum(70 for (p, i), (q, j) in zip(ts, ts[1:]) if i != j and q - p < 6); order = [i for _, i in ts]; z += 160 * sum(order[a] == order[b] != order[a + 1] for a in range(len(order)) for b in range(a + 2, len(order)))
            for i in I["l"] + I["r"]:                                            # two dotted lines never cross
                for j in I["t"] + I["b"]:
                    for _, t, b, _ in R[i][S[i]]:
                        for _, u, d, _ in R[j][S[j]]:
                            z += 80 * ((u < b[0] if S[i] == "l" else u > b[2]) and (t < d[1] if S[j] == "t" else t > d[3]))
            return dict(cost=z, k=k, tx=tx, ty=ty, A=A, S=S, M=M, T=T, E=[[q[2:] for q in R[i][S[i]]] for i in range(n)]) if full else dict(cost=z)
        rnd = np.random.default_rng(5); best = None
        for turn in range(14):
            S = [min(far[i], key=far[i].get) for i in range(n)] if turn == 0 else ["lr"[int(rnd.integers(0, 2))] for _ in range(n)] if turn < 5 else ["lrtb"[int(rnd.integers(0, 4))] for _ in range(n)]; got = place(S)["cost"]; more = True
            while more:
                more = False
                for i in rnd.permutation(n):
                    for s in "lrtb":
                        if s != S[i]:
                            U = S[:]; U[i] = s; q = place(U)["cost"]
                            if q < got - .01:
                                S, got, more = U, q, True
                for i in range(n):
                    for j in range(i):
                        if S[i] != S[j]:
                            U = S[:]; U[i], U[j] = U[j], U[i]; q = place(U)["cost"]
                            if q < got - .01:
                                S, got, more = U, q, True
            if best is None or got < best[0]:
                best = (got, S)
        out = place(best[1], 1); assert "k" in out, (self.key, "the words find no place"); return out

    # ---- the drawing
    def scene(self, key, face, sheet, title, refs, probes, behind, away, mine, items, way, ends, slot, legend, still, G, more, inner):
        c, B = self.c, self.b; k, tx, ty, A, S = (G[q] for q in ("k", "tx", "ty", "A", "S")); self.k, self.tx, self.ty = k, tx, ty; pt = lambda x, y: (round(tx + x * k, 1), round(ty + y * k, 1)); X = lambda v: round(tx + v / 100 * k, 1); Y = lambda v: round(ty + v / 100 * k, 1); Z = lambda v: round(v / 100 * k, 1); out, used = [], []
        sees = lambda b: X(b[2]) > A[0] - 5 and X(b[0]) < A[2] + 5 and Y(b[3]) > A[1] - 5 and Y(b[1]) < A[3] + 5; path = lambda p, z=0: "M" + "L".join(f"{X(p[i])} {Y(p[i + 1])}" for i in range(0, len(p), 2)) + ("z" if z else ""); spot = self.spots([r for r in mine], pt); part = lambda r: c["parts"][B.at[r]]
        refs = refs + [r for r in away if part(r)[1] == face and r[:2] != "TP" and A[0] < spot[r][0] and spot[r][2] < A[2] and A[1] < spot[r][1] and spot[r][3] < A[3]]; probes = [r for r in probes if A[0] + 4 < spot[r][0] and spot[r][2] < A[2] - 4 and A[1] + 4 < spot[r][1] and spot[r][3] < A[3] - 4]; own = {B.at[r] for r in [*refs, *probes]}; jack = B.at["J101"]; lit = {n for n in {n for n, _ in way} | {e["net"] for e in ends} if self.old or self.tone(n) not in ("sig", "sigb", "sigc")}; glow = {n for n, _ in way} | {n for n, *_ in self.thin if self.tone(n) not in ("sig", "sigb", "sigc")}; foot = [(n, p) for n, p in B.pads[jack] if (p[8] < 0 or p[8] == (self.last if face else 0)) and sees([p[2] - 1, p[3] - 1, p[2] + 1, p[3] + 1])]
        self.past = set(); bare = [(r, b, *q) for i, (r, b, *q) in enumerate(c["parts"]) if i not in own and b == face and r != "J101" and sees(q)]
        low = [v for e in c["edge"] for u, v in zip(e[::2], e[1::2]) if v > c["h"] * .97]; inside = A[0] > X(0) + 2 and A[2] < X(c["w"]) - 2 and A[1] > Y(0) + 2 and A[3] < Y(min(low)) - 2
        out.append((f'<rect class="patch" x="{A[0]}" y="{A[1]}" width="{A[2] - A[0]:.1f}" height="{A[3] - A[1]:.1f}"/>' if inside else f'<path class="pcb" d="{"".join(path(e, 1) for e in c["edge"])}"/>') + '<path class="shade" d="' + "".join(f"M{X(q[0])} {Y(q[1])}H{X(q[2])}V{Y(q[3])}H{X(q[0])}z" for r, b, *q in bare) + f'"/><path class="shade f" d="{"".join(B.pad(p, X, Y, Z) for n, p in foot if n not in lit)}"/><g class="part" data-r="J101">' + "".join(f'<path class="pad t-{self.tone(n)}" d="{B.pad(p, X, Y, Z)}"/>' for n, p in foot if n in lit) + "</g>")
        frames = [f for it in items for _, f in it["at"] if f]; out += [f'<rect class="team" x="{pt(f[0], 0)[0]}" y="{pt(0, f[1])[1]}" width="{(f[2] - f[0]) * k:.1f}" height="{(f[3] - f[1]) * k:.1f}" rx="5"/>' for f in frames]
        for n in sheet.nets:                                                     # the thin lines between the parts wait for the mouse
            if self.tone(n) in ("sig", "sigb", "sigc", "sw") and n != "GND" and not n.startswith("unconnected-"):
                P = self.tree(n, mine, sheet.pin)
                if P:
                    out.append(f'<g class="net quiet t-{self.tone(n)}" data-n="{escape(n)}"><path class="wire" d="{"".join(lead.curve(lead.square([pt(*p) for p in q], 6), 5) for q in P)}"/></g>')
        # the ways on the screen: each ends in its flag
        ways = [(n, [list(p) for p in P]) for n, P in self.ways(way, pt)]; flag = {}
        for j, e in enumerate(ends):
            if e.get("off"):
                p = pt(*e["p"]); flag[j] = [p[0] + e["off"][0], p[1] + e["off"][1], p[0] + e["off"][2], p[1] + e["off"][3]]; q = min(((math.dist(P[i], p), P, i) for _, P in ways for i in (0, -1)), key=lambda z: z[0], default=None)
                if q and q[0] < 7 and e["bend"]:
                    bx, by = e["bend"]; R = flag[j]; o = [((R[0] if bx > 0 else R[2]) if bx else q[1][q[2]][0]), ((R[1] if by > 0 else R[3]) if by else q[1][q[2]][1])]; q[1].insert(0 if q[2] == 0 else len(q[1]), o)
        lanes = {}; edge = pt(0, c["h"] / 100)[1]
        if slot:
            J = sorted((j for j, e in enumerate(ends) if e in slot), key=lambda j: ends[j]["p"][0]); xs = [pt(ends[j]["p"][0], 0)[0] for j in J]; mid = spread([(x, self.size_(ends[j])[0] + 8) for x, j in zip(xs, J)], A[0] + 4, A[2] - 4); tops = {}
            for j, x, m, s in zip(J, xs, mid, stairs(list(zip(xs, mid)))):
                tw, th = self.size_(ends[j]); flag[j] = [m - tw / 2, edge + 20, m + tw / 2, edge + 20 + th]; lanes[j] = (m, edge + 5 + 6 * s); tops[j] = edge + 20
            ways, tied = self.join(ways, [(e["p"], e["words"], e["net"]) for e in ends], lanes, pt, tops)
        if not self.old:                                                         # two ways that end at the two pads of a part meet in its middle
            for r in refs:
                Q = {str(p[1]): p for _, p in B.pads[B.at[r]]}
                if r in away or r in self.ends or r[0] not in "RLDF" or r[:2] == "RN" or len(Q) != 2:
                    continue
                tip = []
                for p in Q.values():
                    u, v = pt(p[2] / 100, p[3] / 100); hx, hy = p[4] / 200 * k + 1, p[5] / 200 * k + 1; tip.append(next(((P, i, (u, v)) for _, P in ways for i in (0, -1) if abs(P[i][0] - u) < hx and abs(P[i][1] - v) < hy), None))
                if all(tip) and tip[0][0] is not tip[1][0]:
                    (_, _, a), (_, _, b) = tip; m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; lev = abs(a[0] - b[0]) > abs(a[1] - b[1])
                    for P, i, (u, v) in tip:
                        for q in ([u, v], m) if math.dist(P[i], (u, v)) > 1.5 and abs(P[i][1 if lev else 0] - (v if lev else u)) > .7 else (m,):
                            P.append(list(q)) if i == -1 else P.insert(0, list(q))
        signs = self.signs([r for r in refs if r not in away and (r[0] != "C" or self.caps or self.old)], ways, pt); hit = lambda R, d, L: any(min(a[0], e[0]) - d < R[2] and max(a[0], e[0]) + d > R[0] and min(a[1], e[1]) - d < R[3] and max(a[1], e[1]) + d > R[1] for P in L for a, e in zip(P, P[1:])); fine = [[pt(*q) for q in P] for _, P, _ in [*self.twig, *self.thin]]; cut = lambda R, d: hit(R, d, [P for _, P in ways]) or hit(R, d / 2, [*fine, *(P for _, P in thread)]); plates = []; told = {r for it in items if not it.get("tag") for r in it["refs"]}; light = {r for it in items if it["major"] for r in it["refs"]} | {r for r in refs for n, _ in B.pads[B.at[r]] if r in signs or r in self.boxes}

        thread = []                                                             # copper is thick; what runs inside a part is thin, as on the drawing
        if not self.old:
            for r, (kind, x, y, turn, l, box) in list(signs.items()):
                h = l / 2; v = turn in (90, 270); R = [q + d for q, d in zip(self.solid(r, pt)[0], (1, 1, -1, -1))] if kind == "S" else self.rind(r, pt, v, [x - (12 if v else h), y - (h if v else 12), x + (12 if v else h), y + (h if v else 12)]); own = {n for n, _ in B.pads[B.at[r]]}; new, zs, mine_ = [], [], []
                for (n, P), z in zip(ways, self.deep):
                    a, i = cutout(P, R) if n in own or kind == "S" and any(math.dist(p, (x, y)) < 1 for p in (P[0], P[-1])) else ([P], []); new += [(n, L) for L in a]; zs += [z] * len(a); mine_ += [(n, L) for L in i]
                ways, self.deep = new, zs; thread += mine_; mine_ = [P for _, P in mine_]
                if kind == "S":                                                  # the switch lies on the line that runs through the chip
                    arm = [L if math.dist(L[0], (x, y)) < 1 else L[::-1] for L in mine_ if min(math.dist(L[0], (x, y)), math.dist(L[-1], (x, y))) < 1]; lev = all(abs(L[0][1] - L[1][1]) < .5 for L in arm); up = all(abs(L[0][0] - L[1][0]) < .5 for L in arm)
                    if arm and (lev or up):
                        h = min(22, *(math.dist(L[0], L[1]) for L in arm)); g = 10 * max(1, min(1.45, h / 15)); signs[r] = ("K" if r in self.shut else "S", x, y, 0 if lev else 90, 2 * h, [x - (h if lev else g), y - (g if lev else h), x + (h if lev else g), y + (g if lev else h)])

            for r, R in self.slim.items():
                own = {n for n, _ in B.pads[B.at[r]]}; new, zs = [], []
                for (n, P), z in zip(ways, self.deep):
                    a, i = cutout(P, R) if n in own else ([P], []); new += [(n, L) for L in a]; zs += [z] * len(a); thread += [(n, L) for L in i]
                ways, self.deep = new, zs
            for r, (R, _) in self.boxes.items():
                own = {n for n, _ in B.pads[B.at[r]]}; new, zs = [], []
                for (n, P), z in zip(ways, self.deep):
                    a = cutout(P, R)[0] if n in own else [P]; lev = R[2] - R[0] > R[3] - R[1]
                    for L in a:
                        for e in (0, -1):
                            u, v, w = (L[0], L[1], L[2]) if e == 0 and len(L) > 2 else (L[-1], L[-2], L[-3]) if len(L) > 2 else (None,) * 3
                            if u and any(abs(v[0] - X(p[2])) < p[4] / 200 * k + 1 and abs(v[1] - Y(p[3])) < p[5] / 200 * k + 1 for _, p in B.pads[B.at[r]]) and min(abs(u[0] - R[0]), abs(u[0] - R[2]), abs(u[1] - R[1]), abs(u[1] - R[3])) < 1 and math.dist(u, v) < 1.1 * max(p[4] if lev else p[5] for _, p in B.pads[B.at[r]]) / 100 * k and (abs(u[1] - v[1]) < .5 and abs(v[0] - w[0]) < .5 if lev else abs(u[0] - v[0]) < .5 and abs(v[1] - w[1]) < .5):
                                L.pop(e)
                    new += [(n, L) for L in a]; zs += [z] * len(a)
                ways, self.deep = new, zs
            for a, b in self.thru:                                               # through a chip, from pin to pin
                (n, p), (m, q) = (next((n, p) for n, p in B.pads[B.at[w.split(".")[0]]] if str(p[1]) == w.split(".")[1]) for w in (a, b)); s = self.solid(a.split(".")[0], pt)[0]; x, y = pt(p[2] / 100, p[3] / 100); u, v = pt(q[2] / 100, q[3] / 100); cx, cy = (s[0] + s[2]) / 2, (s[1] + s[3]) / 2; flat = p[4] > p[5]
                thread.append((n, [(x, y), (x, cy), (u, cy), (u, v)] if not flat else [(x, y), (cx, y), (cx, v), (u, v)]))

        busy_ = {f"{a}" for q in self.thru for a in q} | set(self.named) | {q.partition(">")[0] for q in self.volts}; first = [*ways, *thread, *((n, [pt(*q) for q in P]) for n, P, _ in [*self.twig, *self.thin])]

        def serves(r, n, p):
            """does a line of this page end or pass at this leg"""
            return f"{r}.{p[1]}" in busy_ or any(m == n and hit([X(p[2] - p[4] / 2), Y(p[3] - p[5] / 2), X(p[2] + p[4] / 2), Y(p[3] + p[5] / 2)], 1, [P]) for m, P in first)

        def cap(r, p, x0, y0, x1, y1):
            """the coloured end of a part: as wide as its pad, or only the metal cap of the real part, so that the number keeps the middle"""
            a, b, u, v = max(x0, X(p[2] - p[4] / 2)), max(y0, Y(p[3] - p[5] / 2)), min(x1, X(p[2] + p[4] / 2)), min(y1, Y(p[3] + p[5] / 2))
            if self.short:
                P = [q for _, q in B.pads[B.at[r]]]
                if abs(P[0][2] - P[-1][2]) > abs(P[0][3] - P[-1][3]):
                    w = min(.2 * (x1 - x0), .75 * k) if not self.lay else max(.15 * (x1 - x0), min(.28 * (x1 - x0), .75 * k, (x1 - x0 - width(r, 11, 600) - 4) / 2)); a, u, b, v = (x0, x0 + w, y0, y1) if a + u < x0 + x1 else (x1 - w, x1, y0, y1)
                else:
                    w = min((.28 if self.lay else .2) * (y1 - y0), .75 * k); b, v, a, u = (y0, y0 + w, x0, x1) if b + v < y0 + y1 else (y1 - w, y1, x0, x1)
            return f'x="{a + .9:.1f}" y="{b + .9:.1f}" width="{u - a - 1.8:.1f}" height="{v - b - 1.8:.1f}"'

        def body(r, cls=""):
            q = part(r)[2:]; x0, y0, x1, y1 = X(q[0]), Y(q[1]), X(q[2]), Y(q[3]); box = f'<rect class="body" x="{x0}" y="{y0}" width="{x1 - x0:.1f}" height="{y1 - y0:.1f}" rx="2.5"/>'; s = spot[r]; return f'<g class="part{cls}{" dnp" if "DNP" in Sheet.lib.part[r][1] else ""}" data-r="{r}"><rect class="hit" x="{s[0] - 3:.1f}" y="{s[1] - 3:.1f}" width="{s[2] - s[0] + 6:.1f}" height="{s[3] - s[1] + 6:.1f}"/>' + "".join(f'<path class="leg{f" lit t-{self.tagged[f"{r}.{p[1]}"]}" if f"{r}.{p[1]}" in self.tagged else f" lit t-{self.tone(n)}" if n != "GND" and (n in glow and r[0] not in "UQ" or self.lay and r not in away and serves(r, n, p)) else "" if self.old or r[0] not in "UQ" or r in away else " use" if serves(r, n, p) else " off"}" d="{B.pad(p, X, Y, Z)}"/>' for n, p in B.pads[B.at[r]] if r[0] != "J" and r not in self.ends and r not in self.plain) + box + "".join(f'<rect class="leg end t-{"gnd" if n == "GND" else self.tone(n)}" {cap(r, p, x0, y0, x1, y1)} rx="1.5"/>' for n, p in B.pads[B.at[r]] if r in self.ends) + ("".join(f'<path class="leg plug t-{self.tone(n)}" d="{B.pad(p, X, Y, Z)}"/>' for n, p in B.pads[B.at[r]]) if r[0] == "J" else "") + "</g>"

        def number(r):
            """its number, beside the way when the way runs over the middle of the part"""
            if r[0] == "J" or r in self.blank:                                   # a plug shows its contacts
                return ""
            b = [X(part(r)[2]), Y(part(r)[3]), X(part(r)[4]), Y(part(r)[5])]; s = spot[r]; best = None
            if r in self.boxes:                                                  # a resistor is a box: its number stands in it or beside it
                b = s = self.boxes[r][0]
            if self.lay and r in self.ends and b[2] - b[0] > b[3] - b[1]:            # between its metal caps
                w = max(.15 * (b[2] - b[0]), min(.28 * (b[2] - b[0]), .75 * k, (b[2] - b[0] - width(r, 11, 600) - 4) / 2)); b = s = [b[0] + w - 1, b[1], b[2] - w + 1, b[3]]
            row = not self.old and any(r in it["refs"] and len(it["refs"]) > 2 for it in items)
            for up in (0, 1):
                if up and row and (r[0] != "R" or best and best[0] < 200):      # in a row the numbers stand level; a lone upright resistor may stand on end, a bank of capacitors has its words
                    break
                for z in (13, 12, 11, 10, 9) if self.old or r not in told else (13, 12, 11):
                    n = width(r, z, 600); w, h = (n, z) if not up else (z, n); a = s if min(s[2] - s[0], s[3] - s[1]) < 26 else b
                    if w + 3 > a[2] - a[0] or h * (1 if up else .86) + (3 if up else 0) > a[3] - a[1]:
                        continue
                    for u in sorted({(a[0] + a[2]) / 2, a[0] + w / 2 + 3, a[2] - w / 2 - 3, a[0] + w / 2 + 8, a[2] - w / 2 - 8}, key=lambda u: abs(u - (a[0] + a[2]) / 2)):
                        for v in sorted({(a[1] + a[3]) / 2, a[1] + h / 2 + 2, a[3] - h / 2 - 2, a[1] + (a[3] - a[1]) * .3, a[1] + (a[3] - a[1]) * .7}, key=lambda v: abs(v - (a[1] + a[3]) / 2)):
                            Q = [u - w / 2, v - h / 2, u + w / 2, v + h / 2]; bad = 90 * (not self.old and (Q[0] < a[0] + 2.4 or Q[2] > a[2] - 2.4)) + 200 * (hit(Q, 3, [P for _, P in thread]) if self.lay else cut(Q, 3 if self.old else 1 if r in self.boxes else 6)) + 200 * (r in signs and over(Q, signs[r][5], 1)) + 200 * any(over(Q, q, 2.5) for q in zeros) + 9 * (Q[0] < a[0] + 6 or Q[2] > a[2] - 6); cost = bad + 30 * up + 6 * (13 - z) + .5 * math.dist((u, v), ((a[0] + a[2]) / 2, (a[1] + a[3]) / 2))
                            if best is None or cost < best[0]:
                                best = (cost, u, v, z, up, Q)
            if not best or best[0] >= 200:
                return ""
            _, u, v, z, up, Q = best; plates.append(Q); return f'<g class="part over" data-r="{r}"><text class="on{"" if r in light else " mid"}" x="{u:.1f}" y="{v:.1f}" font-size="{z}" font-weight="600" text-anchor="middle" dominant-baseline="central"{f""" transform="rotate(-90 {u:.1f} {v:.1f})" """ if up else ""}>{r}</text></g>'
        asleep = [r for r in mine if part(r)[1] != face and r not in behind and not self.old and A[0] < spot[r][0] and spot[r][2] < A[2] and A[1] < spot[r][1] and spot[r][3] < A[3]]      # on the other side: seen only under the mouse
        row_ = sorted(refs, key=lambda r: -(spot[r][2] - spot[r][0]) * (spot[r][3] - spot[r][1])); out += [body(r, " away") for r in row_ if r in away]
        for r in sorted([*(r for r in behind if r not in self.twin), *asleep], key=lambda r: -(spot[r][2] - spot[r][0])):
            s = spot[r]; out.append(f'<g class="part rear{" asleep" if r in asleep else ""}{" firm" if r in self.firm else ""}" data-r="{r}"><rect class="body" x="{s[0]:.1f}" y="{s[1]:.1f}" width="{s[2] - s[0]:.1f}" height="{s[3] - s[1]:.1f}" rx="2.5"/></g>')
        under = len(out); out += [body(r, "" if r in light else " calm") for r in row_ if r not in away]; out += [body(r, " twin") for r in behind if r in self.twin]
        dim = False; inside = lambda p: A[0] + 8 < p[0] < A[2] - 8 and A[1] + 8 < p[1] < A[3] - 8; twigs = [(n, [pt(*q) for q in P], z) for n, P, z in [*self.twig, *(q for q in self.ringed if inside(pt(*q[1][-1])) and inside(pt(*q[1][0])))]] + [(n, lead.square([pt(*q) for q in P], 9), z) for n, P, z in self.thin]; weak = ("sig", "sigb", "sigc"); below = set(); dull = set()
        if not self.old:
            twigs = self.trim(twigs, [r for r in refs if r not in away], glow, X, Y, dull)
        for r in refs if not self.lay else ():
            q = part(r)[2:]; b = (X(q[0]), Y(q[1]), X(q[2]), Y(q[3])); nets = {n for n, _ in B.pads[B.at[r]]}; tones = {self.tone(n) for n in nets} - set(weak)
            for n, P in [*ways, *((n, P) for n, P, _ in twigs)]:
                if r not in away and n not in nets and self.tone(n) not in tones and r not in signs and r not in self.boxes and any(min(u[0], v[0]) < b[2] - 1 and max(u[0], v[0]) > b[0] + 1 and min(u[1], v[1]) < b[3] - 1 and max(u[1], v[1]) > b[1] + 1 for u, v in zip(P, P[1:])):
                    below.add(n); self.past.add(r)
        for deep_ in (1, 0):
            for n in dict.fromkeys(n for n, *_ in twigs if (n in below) == deep_):
                L = [(P, z) for m, P, z in twigs if m == n]; d = ["".join(lead.curve(P, 6) for P, z in L if z == q) for q in (0, 1)]; out.insert(under if self.low_ or self.lay else len(out), f'<g class="net t-{self.tone(n)}" data-n="{escape(n)}"><path class="twigb" d="{"".join(d)}"/>' + (f'<path class="twig" d="{d[0]}"/>' if d[0] else "") + (f'<path class="twig deep" d="{d[1]}"/>' if d[1] else "") + "".join(f'<circle class="knot" cx="{P[-1][0]}" cy="{P[-1][1]}" r="3"/>' for P, _ in L if not self.low_ and not self.lay and (round(P[-1][0]), round(P[-1][1])) not in dull) + "</g>"); used.append(self.tone(n)); dim = dim or any(z for _, z in L)
            for n, deep in sorted(dict.fromkeys((n, z) for (n, _), z in zip(ways, self.deep) if (n in below) == deep_), key=lambda q: not q[1]):
                d = "".join(lead.curve(P, 9) for (m, P), z in zip(ways, self.deep) if m == n and z == deep); thin = " s" if self.tone(n) in weak else ""; out.insert(under if (deep or self.lay) and not self.old else len(out), f'<g class="net t-{self.tone(n)}" data-n="{escape(n)}"><path class="hit" d="{d}"/><path class="wayb{thin}" d="{d}"/><path class="way{thin}{" deep" if deep else ""}" d="{d}"/></g>'); used.append(self.tone(n)); used += ["deep"] * (deep and n != "GND")
            if deep_:
                out += [f'<rect class="veil" x="{X(q[0])}" y="{Y(q[1])}" width="{X(q[2]) - X(q[0]):.1f}" height="{Y(q[3]) - Y(q[1]):.1f}" rx="2.5"/>' for q in (part(r)[2:] for r in refs if r in self.past)]
        zeros = [self.spread_(kind, pt(*p), turn) for kind, p, turn in self.added]; out += [f'<g class="net t-{self.tone(n)}" data-n="{escape(n)}"><path class="way deep faint{" s" if self.tone(n) in weak else ""}" d="{lead.curve(P, 9)}"/></g>' for (n, P), z in zip(ways, self.deep) if z and not self.old and not self.lay]
        for r in refs if ways and not self.old else ():                          # the end of a part that stands on the ground carries the same sign as on the drawing
            if r in light and r[0] in "RCLDF" and r[:2] != "RN" and len(B.pads[B.at[r]]) == 2:
                for n, p in B.pads[B.at[r]]:
                    x, y = pt(p[2] / 100, p[3] / 100); w_, h_ = p[4] / 100 * k, p[5] / 100 * k
                    q = self.stem.get((r, str(p[1])))
                    if q:
                        u, v = pt(q[0], q[1]); l = round(q[3] * k, 1); used.append("zero"); d = f"M{u} {v}v6M{u - 6} {v + 6}h12l-6 7z" if q[2] == "b" else f"M{u} {v}h{l if q[2] == 'r' else -l}v5M{u + (l - 6 if q[2] == 'r' else -l - 6):.1f} {v + 5}h12l-6 7z"; zeros.append([u - 7, v, u + 7, v + 14] if q[2] == "b" else [u - l - 7, v, u, v + 13] if q[2] == "l" else [u, v, u + l + 7, v + 13]); out.append(f'<path class="gndb" d="{d}"/><path class="gndm" d="{d}"/>'); continue
                    if n == "GND" and f"{r}.{p[1]}" not in self.nostem and min(w_, h_) > 9.5 and not any(m == "GND" and hit([x - w_ / 2, y - h_ / 2, x + w_ / 2, y + h_ / 2], 0, [P]) for m, P in ways):
                        s = min(1.25, min(w_, h_) / 13); used.append("zero"); zeros.append([x - 5 * s, y - 3 * s, x + 5 * s, y + 3.6 * s]); out.append(f'<path class="gndm" d="M{x - 5 * s:.1f} {y - 2.6 * s:.1f}h{10 * s:.1f}l{-5 * s:.1f} {6 * s:.1f}z"/>')
        for x, y, s_ in self.gnds:                                               # the same sign, put by hand
            u, v = pt(x, y); d = f"M{u} {v}v6M{u - 6} {v + 6}h12l-6 7z" if s_ == "b" else f"M{u} {v}v3M{u - 5} {v + 3}h10l-5 6z" if s_ == "s" else f"M{u} {v}h{12 if s_ == 'r' else -12}v5M{u + (6 if s_ == 'r' else -18)} {v + 5}h12l-6 7z"; used.append("zero"); zeros.append([u - 18, v, u + 18, v + 14]); out.append(f'<path class="gndb" d="{d}"/><path class="gndm" d="{d}"/>')
        out += [f'<g class="net t-{self.tone(n)}" data-n="{escape(n)}"><path class="thr" d="{"".join(lead.curve(P, 6) for m, P in thread if m == n)}"/></g>' for n in dict.fromkeys(n for n, _ in thread)]; out += [self.sign(*q) for q in signs.values()]; out += [f'<g class="part over" data-r="{r}"><rect class="resb" x="{q[0]:.1f}" y="{q[1]:.1f}" width="{q[2] - q[0]:.1f}" height="{q[3] - q[1]:.1f}" rx="2"/></g>' for r, (q, tiny) in self.boxes.items() if tiny]; out += [f'<g class="part over" data-r="{r}"><rect class="hit" x="{s[0]:.1f}" y="{s[1]:.1f}" width="{s[2] - s[0]:.1f}" height="{s[3] - s[1]:.1f}"/></g>' for r in refs if not self.old and r not in away and r[0] in "UQ" for s in [self.solid(r, pt)[0]] if min(s[2] - s[0], s[3] - s[1]) < 34 and cut(s, 0)]; out += [f'<rect class="resb" x="{pt(x, y)[0] - w * k / 2:.1f}" y="{pt(x, y)[1] - h * k / 2:.1f}" width="{w * k:.1f}" height="{h * k:.1f}" rx="2"/>' for x, y, w, h in self.cells]
        for q, (w, sd, lift) in [(q, w) for q, w in self.named.items() if isinstance(w, tuple) and len(w) == 3]:      # legs on the upper or lower side: a thin line goes up from the leg, its name stands beside the end, as on steps
            r, i = q.rsplit(".", 1); n, p = next((n, p) for n, p in B.pads[B.at[r]] if str(p[1]) == i); x, y = pt(p[2] / 100, p[3] / 100); s = self.solid(r, pt)[0]; low_ = y > (s[1] + s[3]) / 2; e = s[3] if low_ else s[1]; v = e - lift if low_ else e + lift; g = 7 if sd == "r" else -7; l = width(w, 12 if self.lay else 11.5, 400)
            zeros.append([x - 2, min(e, v), x + 2, max(e, v)]); zeros.append([x + g, v - 6, x + g + l, v + 6] if sd == "r" else [x + g - l, v - 6, x + g, v + 6]); out.append(f'<path class="stair{f" on t-{self.tone(n)}" if self.lay else ""}" d="M{x:.1f} {e:.1f}V{v:.1f}H{x + g * .6:.1f}"/><text class="pinw{" hi" if self.lay else ""}" x="{x + g:.1f}" y="{v + 4:.1f}" font-size="{12 if self.lay else 11.5}" text-anchor="{"start" if sd == "r" else "end"}">{escape(w)}</text>')
        for q, w in self.named.items():                                          # the name of a pin, inside the chip
            if isinstance(w, tuple) and len(w) == 3:
                continue
            w, dx = w if isinstance(w, tuple) else (w, 0); r, i = q.rsplit(".", 1); n, p = next((n, p) for n, p in B.pads[B.at[r]] if str(p[1]) == i); x, y = pt(p[2] / 100, p[3] / 100); s = self.solid(r, pt)[0]; left = x < (s[0] + s[2]) / 2; u = s[0] + 6 + dx if left else s[2] - 6 - dx; z_ = 12 if self.lay else 11; l = width(w, z_, 400)
            if y > s[3] - 1 or y < s[1] + 1:
                v = s[3] - 6 if y > s[3] - 1 else s[1] + 6; zeros.append([x - 6, v - l, x + 6, v] if y > s[3] - 1 else [x - 6, v, x + 6, v + l]); out.append(f'<text class="pinw" x="{x + 3.8:.1f}" y="{v:.1f}" font-size="11" text-anchor="{"start" if y > s[3] - 1 else "end"}" transform="rotate(-90 {x + 3.8:.1f} {v:.1f})">{escape(w)}</text>'); continue
            zeros.append([u if left else u - l, y - 6, u + l if left else u, y + 6]); out.append(f'<text class="pinw{" hi" if self.lay else ""}" x="{u:.1f}" y="{y + 3.8:.1f}" font-size="{z_}" text-anchor="{"start" if left else "end"}">{escape(w)}</text>')
        for (n, P), other in [(q, [Q for j, Q in enumerate(ways) if j != i and Q[0] == q[0]]) for i, q in enumerate(ways)] + [((n, P[:1]), [Q for Q in ways if Q[0] == n]) for n, P, _ in twigs if not self.low_]:    # where a line leaves another one stands a dot, as on the drawing
            for p in sorted({tuple(P[0]), tuple(P[-1])}) if not self.old else ():
                if p[1] < pt(0, FINGERS - 1)[1] and any(math.dist(p, Q[0]) > 7 and math.dist(p, Q[-1]) > 7 and any(min(a[0], b[0]) - 1 < p[0] < max(a[0], b[0]) + 1 and min(a[1], b[1]) - 1 < p[1] < max(a[1], b[1]) + 1 for a, b in zip(Q, Q[1:])) for _, Q in other) and not any(q[5][0] < p[0] < q[5][2] and q[5][1] < p[1] < q[5][3] for q in signs.values()):
                    out.append(f'<g class="net t-{self.tone(n)}"><circle class="tee" cx="{p[0]:.1f}" cy="{p[1]:.1f}" r="{4.2 if self.tone(n) in weak else 5.4}"/></g>')
        on = lambda p, Q: math.dist(p, Q[0]) > 5 and math.dist(p, Q[-1]) > 5 and any(min(a[0], b[0]) - 1 < p[0] < max(a[0], b[0]) + 1 and min(a[1], b[1]) - 1 < p[1] < max(a[1], b[1]) + 1 for a, b in zip(Q, Q[1:]))
        for n, p in sorted({(n, (round(p[0], 1), round(p[1], 1))) for i, (n, P, _) in enumerate(twigs) for p in (P[0], P[-1]) if any(j != i and m == n and on(p, Q) for j, (m, Q, _) in enumerate(twigs))}) if not self.old else ():      # a thin line leaves another one
            out.append(f'<g class="net t-{self.tone(n)}"><circle class="tee" cx="{p[0]}" cy="{p[1]}" r="3.6"/></g>')
        out += [f'<g class="net t-{self.tone(n)}"><circle class="tee" cx="{pt(x, y)[0]}" cy="{pt(x, y)[1]}" r="4.2"/></g>' for x, y, n in self.dots]      # put by hand
        for t, n, P in self.sense:
            only, free, fat = t[-1] == "-", t[-1] == ">", t[-1] == "="; t = t.rstrip("->="); P = [pt(*q) for q in P]; (x0, y0), (x1, y1) = P[-2:]; l = math.dist(P[-2], P[-1]) or 1; d = lead.curve(P, 6); used.append(t)
            if fat:                                                          # the way itself, in its full width, through the body
                out.append(f'<g class="net t-{t}" data-n="{escape(n)}"><path class="way{" s" if t in weak else ""}" d="{d}"/></g>'); continue
            out.append(f'<g class="net t-{t}" data-n="{escape(n)}"><path class="twigb" d="{d}"/><path class="twig" d="{d}"/>' + ("</g>" if only else ("</g>" if free else f'<circle class="tee" cx="{P[0][0]:.1f}" cy="{P[0][1]:.1f}" r="4.2"/></g>') + arrow(x1, y1, (x1 - x0) / l, (y1 - y0) / l, 7)))
        for x, y, w, h, t, words in self.tiles:                                  # what is inside a chip, as a small box; without words: a frame around what stands there
            x, y = pt(x, y); w, h = w * k / 2, h * k / 2
            if t and not words:                                              # only the outline, in the colour of the line that ends at it
                out.append(f'<g class="t-{t}"><rect x="{x - w:.1f}" y="{y - h:.1f}" width="{2 * w:.1f}" height="{2 * h:.1f}" rx="7" style="fill:none;stroke:var(--c);stroke-width:2;pointer-events:none"/></g>'); continue
            if not words:
                out.append(f'<rect x="{x - w:.1f}" y="{y - h:.1f}" width="{2 * w:.1f}" height="{2 * h:.1f}" rx="7" style="fill:var(--body);stroke:var(--dim);stroke-width:1.5"/>'); continue
            out.append(f'<g class="t-{t}"><rect x="{x - w:.1f}" y="{y - h:.1f}" width="{2 * w:.1f}" height="{2 * h:.1f}" rx="5" style="fill:var(--body);stroke:var(--c);stroke-width:2"/></g><text class="role" x="{x:.1f}" y="{y + 4.6:.1f}" font-size="13" font-weight="600" text-anchor="middle">{escape(words)}</text>')
        for r in refs if ways and not self.old and not self.lay else ():         # a part that hangs on the way: a dot where the way meets its pad
            if r in light and r not in signs and r not in self.boxes and r[0] in "CDL" and len(B.pads[B.at[r]]) == 2:
                for n, p in B.pads[B.at[r]]:
                    q = [X(p[2] - p[4] / 2), Y(p[3] - p[5] / 2), X(p[2] + p[4] / 2), Y(p[3] + p[5] / 2)]; L = max((i for m, P in ways if m == n and n != "GND" for i in cutout(P, q)[1]), key=lambda L: sum(math.dist(a, b) for a, b in zip(L, L[1:])), default=None)
                    if L:
                        x, y = (q[0] + q[2]) / 2, (q[1] + q[3]) / 2; u, v = min(((min(max(x, min(a[0], b[0])), max(a[0], b[0])), min(max(y, min(a[1], b[1])), max(a[1], b[1]))) for a, b in zip(L, L[1:])), key=lambda e: math.dist(e, (x, y))); out.append(f'<g class="net t-{self.tone(n)}"><circle class="tee" cx="{u:.1f}" cy="{v:.1f}" r="{4.2 if self.tone(n) in weak else 5.4}"/></g>')
        for x, y, s, t, tone in self.supply.values() if not self.old and (way or self.drawn) else ():
            x, y = pt(x, y); w_ = width(t, 12, 600); used.append(tone); z_ = 5 if tone == "gnd" else 9; d, u, v, an = {"l": (f"M{x} {y}h-{z_}", x - z_ - 3, y + 4.3, "end"), "r": (f"M{x} {y}h{z_}", x + z_ + 3, y + 4.3, "start"), "t": (f"M{x} {y}v-8M{x - 8} {y - 8}h16", x, y - 12, "middle"), "b": (f"M{x} {y}v8M{x - 8} {y + 8}h16", x, y + 21, "middle")}[s]; zeros.append([u - (w_ if an == "end" else w_ / 2 if an == "middle" else 0), v - 11, u + (0 if an == "end" else w_ / 2 if an == "middle" else w_), v + 3]); out.append(f'<g class="volt t-{tone}"><path class="gndb" d="{d}"/><path class="twig" d="{d}"/><text x="{u:.1f}" y="{v:.1f}" font-size="12" font-weight="600" text-anchor="{an}">{t}</text></g>')
        by = lambda q, v: any(min(a[0], b[0]) - 1.5 < q[0] < max(a[0], b[0]) + 1.5 and min(a[1], b[1]) - 1.5 < q[1] < max(a[1], b[1]) + 1.5 for a, b in zip(v, v[1:]))
        for i, (n, P) in enumerate(ways if not self.old else ()):                # two ways with a common beginning: the dot stands where they part
            for m, v in ways[:i] + ways[i + 1:]:
                for u in (P, P[::-1]):
                    if m == n and len(u) > 1 and len(v) > 1 and by(u[0], v) and math.dist(u[0], u[1]) > 1:
                        p = u[0]; run = [(a[0] + (b[0] - a[0]) * f / max(1, int(math.dist(a, b))), a[1] + (b[1] - a[1]) * f / max(1, int(math.dist(a, b)))) for a, b in zip(u, u[1:]) for f in range(int(math.dist(a, b)) + 1)]
                        for q in run:
                            if not by(q, v):
                                break
                            p = q
                        if math.dist(p, u[0]) > 12 and min(math.dist(p, q) for q in (u[-1], v[0], v[-1])) > 7:
                            out.append(f'<g class="net t-{self.tone(n)}"><circle class="tee" cx="{p[0]:.1f}" cy="{p[1]:.1f}" r="{4.2 if self.tone(n) in weak else 5.4}"/></g>')
        if foot and not self.old and len(foot) > 6:                              # what the row of stripes at the edge is
            y0, y1 = min(Y(p[3] - p[5] / 2) for _, p in foot), min(A[3], max(Y(p[3] + p[5] / 2) for _, p in foot)); y = (y0 + y1) / 2; no = sorted([(min(a[0], b[0]) - 9, max(a[0], b[0]) + 9) for _, P in ways for a, b in zip(P, P[1:]) if max(a[1], b[1]) > y - 9 and min(a[1], b[1]) < y + 9] + [(f[0] - 6, f[2] + 6) for f in flag.values() if f[3] > y - 9 and f[1] < y + 9]); xs = sorted(X(p[2]) for _, p in foot); gap = [(a + 4, b - 4) for a, b in zip(xs, xs[1:]) if b - a > 1.9 * (xs[1] - xs[0])]; no = sorted(no + gap); u = max(A[0], xs[0]) + 6; free_ = []
            for a, b in [*no, (min(A[2], xs[-1]) - 6, 1e5)]:
                free_.append((a - u, u, a)); u = max(u, b)
            t = next((t for t in ("контакты: ими карта стоит в слоте", "контакты карты") if y1 - y0 > 22 and max(free_)[0] > width(t, 12, 400) + 22), "")
            if t:
                _, a, b = max(free_); w_ = width(t, 12, 400); x = (a + b) / 2; out.append(f'<rect class="foott" x="{x - w_ / 2 - 8:.1f}" y="{y - 10:.1f}" width="{w_ + 16:.1f}" height="20" rx="5"/><text class="lg" x="{x:.1f}" y="{y + 4.2:.1f}" font-size="12" text-anchor="middle">{t}</text>')
        told_in = {it["refs"][0] for it, q in zip(items, G.get("at") or ()) if q[0] == "in"}; names = {r: "" if r in told_in else number(r) for r in refs if r not in away}; out.append("".join(names.values()) + "".join(number(r) for r in behind if r in self.twin))
        drawn = [(min(a[0], b[0]) - 3, min(a[1], b[1]) - 3, max(a[0], b[0]) + 3, max(a[1], b[1]) + 3) for P in self.runs(G, pt) for a, b in zip(P, P[1:])]
        for r in behind:                                                         # seen through the card: its number only when it does not cover another one
            if r in told and not self.old:                                       # the words beside it carry the number
                continue
            s = spot[r]; n = width(r, 9.5); u, v = (s[0] + s[2]) / 2, (s[1] + s[3]) / 2; ok = lambda Q: A[0] + 2 < Q[0] and Q[2] < A[2] - 2 and A[1] + 2 < Q[1] and Q[3] < A[3] - 2 and not cut(Q, 3) and not any(over(Q, q, 1) for q in [*plates, *flag.values()]) and not any(over(Q, q, -1) for q in drawn) and not any(over(Q, [X(part(z)[2]), Y(part(z)[3]), X(part(z)[4]), Y(part(z)[5])]) for z in refs)
            Q = next((Q for Q in ([[u - n / 2, v - 5, u + n / 2, v + 5]] if s[2] - s[0] > n + 2 else []) + [[x - n / 2, y - 5, x + n / 2, y + 5] for x, y in ((u, s[1] - 7), (u, s[3] + 7), (s[2] + n / 2 + 4, v), (s[0] - n / 2 - 4, v))] if ok(Q)), None)
            if Q:
                plates.append(Q); out.append(f'<g class="part over" data-r="{r}"><text class="on rearn" x="{(Q[0] + Q[2]) / 2:.1f}" y="{(Q[1] + Q[3]) / 2:.1f}" font-size="9.5" font-weight="500" text-anchor="middle" dominant-baseline="central">{r}</text></g>')
        pale = set(); solid = [[X(q[0]), Y(q[1]), X(q[2]), Y(q[3])] for r, b, *q in c["parts"] if b == face and r != "J101"] + [spot[r] for r in refs if r not in away]
        for r in refs if not self.old else ():                                   # the small parts around keep their number: on them, else beside them
            if r not in away or not (A[0] < (spot[r][0] + spot[r][2]) / 2 < A[2] and A[1] < (spot[r][1] + spot[r][3]) / 2 < A[3]):
                continue
            s = [X(part(r)[2]), Y(part(r)[3]), X(part(r)[4]), Y(part(r)[5])]; n = width(r, 10, 500); u, v = (s[0] + s[2]) / 2, (s[1] + s[3]) / 2; free = lambda Q: max(A[0], X(0)) + 2 < Q[0] and Q[2] < min(A[2], X(c["w"])) - 2 and max(A[1], Y(0)) + 1 < Q[1] and Q[3] < min(A[3], Y(c["h"])) - 2 and not cut(Q, 2) and not any(over(Q, q, 1) for q in plates) and not any(over(Q, q, 5) for q in flag.values()) and not any(over(Q, q, -1) for q in drawn)
            Q = next((Q for Q in ([[u - n / 2, v - 5, u + n / 2, v + 5]] if s[2] - s[0] > n + 3 and s[3] - s[1] > 10 else []) if free(Q)), None) or next((Q for Q in ([u - n / 2, s[1] - 12, u + n / 2, s[1] - 2], [u - n / 2, s[3] + 2, u + n / 2, s[3] + 12], [s[2] + 3, v - 5, s[2] + 3 + n, v + 5], [s[0] - 3 - n, v - 5, s[0] - 3, v + 5]) if free(Q) and not any(over(Q, q, -1) for q in solid)), None)
            if Q:
                pale.add(r); plates.append(Q); out.append(f'<g class="part over" data-r="{r}"><text class="on rearn hid" x="{(Q[0] + Q[2]) / 2:.1f}" y="{(Q[1] + Q[3]) / 2:.1f}" font-size="10" font-weight="500" text-anchor="middle" dominant-baseline="central">{r}</text></g>')
        busy = [list(f) for f in flag.values()] + [[x - w / 2, y - h / 2, x + w / 2, y + h / 2] for (x, y), w, h, *_ in self.pinned(inner, pt)] + plates + [spot[r] for r in refs]
        for r in probes:                                                         # a place to measure: a ring with its name
            s = spot[r]
            if any(over(s, f, -2) for f in flag.values()):
                continue
            x, y = (s[0] + s[2]) / 2, (s[1] + s[3]) / 2; z = min(7, max(4.5, (s[2] - s[0]) / 2)); n = width(r, 10.5, 600); L = [[x + z + 3, y - 6, x + z + 3 + n, y + 6], [x - z - 3 - n, y - 6, x - z - 3, y + 6], [x - n / 2, y - z - 14, x + n / 2, y - z - 2], [x - n / 2, y + z + 2, x + n / 2, y + z + 14]]; Q = min(L, key=lambda q: sum(over(q, b) for b in busy) * 10 + cut(q, 5) * 12 + 14 * sum(over(q, d) for d in drawn) + (q[0] < A[0] + 2 or q[2] > A[2] - 2) * 20); busy.append(Q); used.append("tp")
            mild = " mild" if way and not self.old and r not in self.live else ""; told.add(r); out.append(f'<g class="part{mild}" data-r="{r}"><circle class="ring{" live t-" + self.tone(next(n for n, _ in B.pads[B.at[r]])) if r in self.live else ""}" cx="{x:.1f}" cy="{y:.1f}" r="{z:.1f}"/><text class="probe" x="{(Q[0] + Q[2]) / 2:.1f}" y="{Q[3] - 2.4:.1f}" font-size="10.5" font-weight="600" text-anchor="middle">{r}</text></g>')
        for r, b, *q in bare if self.NAMES else ():                              # the largest neighbours keep their names: by them the place is found on the real card
            w_, h_ = Z(q[2] - q[0]), Z(q[3] - q[1]); n = width(r, 11, 400)
            for dx, dy in ((0, 0), (0, -.27), (0, .27), (-.25, 0), (.25, 0), (-.25, -.27), (.25, .27)):
                x, y = (X(q[0]) + X(q[2])) / 2 + dx * w_, (Y(q[1]) + Y(q[3])) / 2 + dy * h_; Q = [x - n / 2, y - 6, x + n / 2, y + 6]
                if w_ > n + 14 and h_ > 26 and X(q[0]) + 3 < Q[0] and Q[2] < X(q[2]) - 3 and Y(q[1]) + 2 < Q[1] and Q[3] < Y(q[3]) - 2 and A[0] + 2 < Q[0] and Q[2] < A[2] - 2 and A[1] + 2 < Q[1] and Q[3] < A[3] - 2 and not any(over(Q, b, 3) for b in busy) and not any(over(Q, b) for b in drawn) and not cut(Q, 6):
                    out.append(f'<text class="landm" x="{x:.1f}" y="{y + 3.8:.1f}" font-size="11" text-anchor="middle">{r}</text>'); break
        self.mids = [pt(*e["p"]) for e in ends if e.get("mid")]
        out += self.heads([q for q in ways if q[0] not in still], refs, spot, signs, plates, flag, pt, [] if self.old else [z for q, z in zip(ways, self.deep) if q[0] not in still])
        for j, e in enumerate(ends):
            if e.get("mid"):                                                     # the flag of a branch: a short line to it
                x, y = pt(*e["p"]); R = flag[j]; u, v = min(max(x, R[0]), R[2]), min(max(y, R[1]), R[3]); l = math.dist((x, y), (u, v)) or 1; dx, dy = (u - x) / l, (v - y) / l; sg = -1 if e["to"] > 0 else 1; out.append(f'<g class="net t-{self.tone(e["net"])}"><path class="way s" d="M{x} {y}L{u:.1f} {v:.1f}"/></g>' + (arrow((x + u) / 2, (y + v) / 2, dx * sg, dy * sg) if l > 15 and e["to"] else ""))
            out.append(self.flag_(e, flag[j]))
        for (x, y), w, h, L, words, sub in self.pinned(inner, pt):               # a name that stands on the board, its arrows go to the pins
            tone = self.tone(L[0][0]); R = [x - w / 2, y - h / 2, x + w / 2, y + h / 2]; z = []
            for n, p in L:
                u, v = X(p[2]), Y(p[3]); s = 1 if v > y else -1; v -= s * Z(p[5]) / 2 if p[5] > p[4] else 0; o = R[3] if s > 0 else R[1]; z.append(f'<path class="tieb" d="M{u} {o:.1f}V{v:.1f}"/><path class="tie" d="M{u} {o:.1f}V{v:.1f}"/><path class="ah" d="M{u} {v:.1f}l-5 {-9 * s}h10z"/>')
            out.append(f'<g class="port t-{tone}" data-n="{escape(L[0][0])}">{"".join(z)}<rect class="tag" x="{R[0]:.1f}" y="{R[1]:.1f}" width="{w:.1f}" height="{h}" rx="5"/>' + "".join(f'<text x="{x:.1f}" y="{R[1] + 15.5 + 16 * i:.1f}" font-size="12.5" font-weight="600" text-anchor="middle">{escape(t)}</text>' for i, t in enumerate(words)) + "".join(f'<text class="low" x="{x:.1f}" y="{R[1] + 16 * len(words) + 12.5 + 13 * i:.1f}" font-size="11.5" text-anchor="middle">{escape(t)}</text>' for i, t in enumerate(sub)) + "</g>")
        out += [self.sign(kind, *pt(*p), turn, 30, self.spread_(kind, pt(*p), turn)) for kind, p, turn in self.added]
        out += [f'<g class="mark"><rect x="{pt(*p)[0] - 10:.1f}" y="{pt(*p)[1] - 10:.1f}" width="20" height="20" rx="4.5"/><text x="{pt(*p)[0]:.1f}" y="{pt(*p)[1] + 4.9:.1f}" font-size="13.5" font-weight="700" text-anchor="middle">{t}</text></g>' for p, t in self.letters]
        for x, y0, y1 in self.splits:                                            # one chip that holds two things
            u, v0 = pt(x, y0); out.append(f'<path class="split" d="M{u} {v0}V{pt(x, y1)[1]}"/>')
        for (x, y), t, a, *z in self.notes:                                      # a name beside a line, in the colour of the line
            u, v = pt(x, y); out.append(f'<text class="lg nt{f" t-{z[0]}" if z and z[0] else ""}" x="{u}" y="{v}" font-size="{12.5 if z and z[0] else 12}"{" font-weight=" + chr(34) + "600" + chr(34) if z and z[0] else ""}{" style=" + chr(34) + "stroke:none" + chr(34) if len(z) > 1 else ""} text-anchor="{a}">{escape(t)}</text>')
        lines, texts = self.outside(items, G, pt)
        for x, y, u, v in self.leads:                                            # a second line from the same words
            (x, y), (u, v) = pt(x, y), pt(u, v); lines.append(f'<g class="call"><path class="leadb" d="M{x} {y}L{u} {v}"/><path class="lead" d="M{x} {y}L{u} {v}"/><circle class="end" cx="{u}" cy="{v}" r="2.6"/></g>')
        clip = f'<clipPath id="w-{key}"><rect x="{A[0]:.1f}" y="{A[1]:.1f}" width="{A[2] - A[0]:.1f}" height="{A[3] - A[1]:.1f}" rx="9"/></clipPath>'
        for it, s in zip(items, S or ()):                                        # words that leave the picture
            x = A[0] - self.gut - it["w"] if s == "l" else 0; self.bad += x < 0
        return f'<svg class="brd plan win" viewBox="0 0 {W} {H}" data-face="{face}" role="img" aria-label="Плата">{clip}<g clip-path="url(#w-{key})">{"".join(out)}</g>{"".join(lines)}{"".join(texts)}{self.rim(face, title, used, legend, any(r not in self.firm for r in behind), A, k, tx, ty, "линии упрощены" if (way or self.drawn) and not self.old else "провода смотри на схеме" if not self.old else "", [q for q in more if not q[0] or not all(names.get(r) for r in q[1].split())], self.rest({*(pale if self.old else ()), *(r for r, s in names.items() if s), *told, *(r for q in more for r in q[1].split())}, face, mine, refs, away, spot, A))}</svg>'

    @staticmethod
    def spread_(kind, p, turn):
        """the place of a switch sign: a small one, or a big one with two letters"""
        a, b = (27, 14) if len(kind) > 1 else (16, 10); a, b = (b, a) if turn in (90, 270) else (a, b); return [p[0] - a, p[1] - b, p[0] + a, p[1] + b]

    def trim(self, twigs, refs, glow, X, Y, dull):
        """a thin line stops at the border of a resistor and at the edge of a pad in its colour; such an end needs no dot"""
        out = []; length = lambda q: sum(math.dist(a, b) for a, b in zip(q, q[1:]))
        for n, P, z in twigs:
            L = [P]
            for r in refs:
                own = [p for m, p in self.b.pads[self.b.at[r]] if m == n]
                if not own or r not in self.boxes and (r[0] not in "RCDLF" or r[:2] == "RN" or len(self.b.pads[self.b.at[r]]) != 2):
                    continue
                p = own[0]; q = self.c["parts"][self.b.at[r]][2:6]; b = [X(q[0]), Y(q[1]), X(q[2]), Y(q[3])]; R = [X(p[2] - p[4] / 2), Y(p[3] - p[5] / 2), X(p[2] + p[4] / 2), Y(p[3] + p[5] / 2)]; new = []
                if r in self.boxes or r in self.skin or b[0] - 3 < R[0] and R[2] < b[2] + 3 and b[1] - 3 < R[1] and R[3] < b[3] + 3:      # its pads lie inside the outline: the line ends at the outline
                    R = self.boxes[r][0] if r in self.boxes else b
                elif n not in glow or n == "GND":
                    continue
                for q in L:
                    a, i = cutout(q, R); new += a if i else [q]
                    for w in a if i else ():
                        for u, v in (w[0], w[-1]):
                            if min(abs(u - R[0]), abs(u - R[2]), abs(v - R[1]), abs(v - R[3])) < .6:
                                dull.add((round(u), round(v)))
                L = new
            out += [(n, q, z) for q in L if length(q) > 2]
        return out

    def outside(self, items, G, pt):
        """the words outside, and the straight lines to them"""
        A, S, M, T, E = (G[q] for q in "ASMTE")
        lines, texts = [], []
        for s in "lrtb":
            I = sorted((i for i in range(len(items)) if S[i] == s), key=lambda i: M[i]); st = self.lanes([(M[i], T[i]) for i in I]); lev = s in "lr"; step = min(13, (self.gut - 12) / max(1, max(st, default=1)))
            for i, lane in zip(I, st):
                it = items[i]; m = M[i]; g = 7 + step * lane; wall = {"l": A[0], "r": A[2], "t": A[1], "b": A[3]}[s]; sg = -1 if s in "lt" else 1; base = wall + sg * (self.gut if lev else self.gut - 6); bus = wall + sg * g; tone = it.get("tag")
                for (b, gap), t in zip(E[i], T[i]):
                    b = [*pt(b[0], b[1]), *pt(b[2], b[3])]; lo, hi = (b[1], b[3]) if lev else (b[0], b[2]); u = (b[0] + b[2]) / 2 if lev else (b[1] + b[3]) / 2; tail = [(u, t), (u, lo if t < lo else hi)] if gap else [({"l": b[0], "r": b[2], "t": b[1], "b": b[3]}[s], t)]; m_ = t if abs(t - m) < 2.5 else m; P = [(base - sg * 4, m_), (bus, m_), (bus, t), *tail] if m_ != t else [(base - sg * 4, t), *tail]; P = P if lev else [(y, x) for x, y in P]; d = lead.curve(P, 4)
                    if tone:
                        u, v = (P[-2], P[-1]) if it["to"] > 0 else (P[1], P[0]); l = math.dist(u, v) or 1; dx, dy = (v[0] - u[0]) / l, (v[1] - u[1]) / l; lines.append(f'<g class="port t-{tone}" data-n="{escape(it["net"])}"><path class="tieb" d="{d}"/><path class="tie" d="{d}"/>' + (f'<path class="ah" d="M{v[0]:.1f} {v[1]:.1f}L{v[0] - 9 * dx - 5 * dy:.1f} {v[1] - 9 * dy + 5 * dx:.1f}L{v[0] - 9 * dx + 5 * dy:.1f} {v[1] - 9 * dy - 5 * dx:.1f}z"/>' if it["to"] and not (self.darts and it["to"] > 0) else "") + "</g>")
                    else:
                        x, y = P[-1]; lines.append(f'<g class="call" data-r="{it["q"]}"><path class="leadb" d="{d}"/><path class="lead{"" if it["major"] else " mild"}" d="{d}"/><circle class="end" cx="{x:.1f}" cy="{y:.1f}" r="2.4"/></g>')
                texts.append(self.words_(it, s, m, base))
        return lines, texts

    def rest(self, seen, face, mine, refs, away, spot, A):
        """who has no number on the picture -> the lines below it"""
        out = []
        for back in (1, 0) if self.old else (1,):
            L = [f"{span(R)} {t.replace('|', ' ')}" for q, t, z in self.aside if z == back for R in [[r for r in q.split() if r not in seen]] if R and t]
            if L:
                out.append((("На обороте: " if not face else "С лицевой стороны: ") if back else "Рядом: ") + "; ".join(L))
        if not self.old:                                                         # what stands beside the way, pale: its number shows under the mouse
            Z = [(r, t.replace("|", " ")) for q, t, z in self.aside if not z for r in q.split() if r not in seen and r[:2] != "TP"]; said = list(dict.fromkeys(t for r, t in Z if r in self.say_)); told = [f"{span([r for r, q in Z if q == t and r in self.say_])} {t}" for t in said]; rest_ = sorted((r for r, _ in Z if r not in self.say_), key=lambda r: ("UQDLR".find(r[0]) % 9, r[:2] != "RN", r))
            if Z:
                out.insert(0, "Ещё рядом: " + "; ".join([*told, *([span(rest_)] if rest_ else [])]))
        if os.environ.get("TALK"):
            lost = [r for r in mine if r not in seen and not any(r in q.split() for q, *_ in self.aside)]; lost and print("   nobody tells about:", *lost, file=sys.stderr)
        return out

    def runs(self, G, pt):
        """the straight pieces of the dotted lines inside the window"""
        A, S, T, E = (G[q] for q in "ASTE"); out = []
        for e, s, L in zip(E, S, T):
            for (b, _), t in zip(e, L):
                b = [*pt(b[0], b[1]), *pt(b[2], b[3])]; out.append({"l": [(A[0], t), (b[0], t)], "r": [(b[2], t), (A[2], t)], "t": [(t, A[1]), (t, b[1])], "b": [(t, b[3]), (t, A[3])]}[s])
        return out

    def heads(self, ways, refs, spot, signs, plates, flag, pt, deep=()):
        """the heads of the arrows: in the middle of every free piece of the way"""
        dark = [[u - 13, v - 13, u + 13, v + 13] for u, v in self.mids] + [[b[0] - 6, b[1] - 6, b[2] + 6, b[3] + 6] for r in refs for b in [spot[r]] if min(b[2] - b[0], b[3] - b[1]) < 46 or r in self.past] + [[q[0] - 6, q[1] - 6, q[2] + 6, q[3] + 6] for r in refs if min(spot[r][2] - spot[r][0], spot[r][3] - spot[r][1]) >= 46 for q in self.solid(r, pt)[1:]] + [[q[5][0] - 8, q[5][1] - 8, q[5][2] + 8, q[5][3] + 8] for q in signs.values()] + [[pt(*p)[0] - 19, pt(*p)[1] - 19, pt(*p)[0] + 19, pt(*p)[1] + 19] for p, _ in self.letters] + [[u - q - 9, v - 20, u + w - q + 9, v + 11] for p, t, a, *_ in self.notes for (u, v), w in [(pt(*p), width(t, 12.5))] for q in [{"start": 0, "middle": w / 2, "end": w}[a]]] + [[q[0] - 7, q[1] - 7, q[2] + 7, q[3] + 7] for q, _ in self.boxes.values()] + [[q[0] - 9, q[1] - 7, q[2] + 9, q[3] + 7] for q in plates] + [[q[0] - 9, q[1] - 9, q[2] + 9, q[3] + 9] for q in flag.values()]; got, keep = [], []; hidden = [[b[0] - 7, b[1] - 7, b[2] + 7, b[3] + 7] for b in spot.values()]
        for i, (n, P) in enumerate(ways):
            fork = [] if self.old else [[p[0] - 13, p[1] - 13, p[0] + 13, p[1] + 13] for j, (m, Q) in enumerate(ways) if j != i and m == n for p in (Q[0], Q[-1]) if min(math.dist(p, P[0]), math.dist(p, P[-1])) > 2]
            D = []
            for a, b in zip(P, P[1:]):
                l = math.dist(a, b); D += [(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, (b[0] - a[0]) / (l or 1), (b[1] - a[1]) / (l or 1), min(f * l, l - f * l) > 9) for f in (min(1, i * 3 / l) if l else 0 for i in range(int(l / 3) + 1))]
            run = []; free = lambda q: q and q[4] and not any(d[0] < q[0] < d[2] and d[1] < q[1] < d[3] for d in (dark + fork + hidden if i < len(deep) and deep[i] else dark + fork))
            for q in D + [None]:
                if free(q) and (not run or math.dist(run[-1][:2], q[:2]) < 30):
                    run.append(q); continue
                if len(run) > 3:
                    m = max(1, round(len(run) / 46)); got += [(len(run), run[int(len(run) * (j + .5) / m)][:4]) for j in range(m)]
                run = [q] if free(q) else []
        keep = [(*pt(x, y), *{"r": (1, 0), "l": (-1, 0), "d": (0, 1), "u": (0, -1)}[d]) for x, y, d in self.arr]
        for l, q in sorted(got, key=lambda q: -q[0]):                            # two heads never stand close together
            if all(math.dist(q[:2], p[:2]) > (60 if l < 12 else 26) for p in keep):
                keep.append(q)
        return [arrow(*q) for q in keep]

    def flag_(self, e, R):
        """the name of an end of the way"""
        t = e["words"].split("|"); z = e["sub"].split("|") if e["sub"] else []; fs, lh = (14, 18) if e["big"] else (12.5, 16); x = (R[0] + R[2]) / 2; return f'<g class="port t-{self.tone(e["net"])}" data-n="{escape(e["net"])}"><rect class="tag" x="{R[0]:.1f}" y="{R[1]:.1f}" width="{R[2] - R[0]:.1f}" height="{R[3] - R[1]:.1f}" rx="5"/>' + "".join(f'<text x="{x:.1f}" y="{R[1] + (18 if e["big"] else 15.5) + lh * i:.1f}" font-size="{fs}" font-weight="600" text-anchor="middle">{escape(s)}</text>' for i, s in enumerate(t)) + "".join(f'<text class="low" x="{x:.1f}" y="{R[1] + lh * len(t) + 13 + 13 * i:.1f}" font-size="11.5" text-anchor="middle">{escape(s)}</text>' for i, s in enumerate(z)) + (badge(R[0] + 1, R[1] + 1, e["nr"]) if e["nr"] else "") + "</g>"

    def words_(self, it, s, m, base):
        """the words of some parts beside their line"""
        x, y, an = (base, m - it["h"] / 2, "end") if s == "l" else (base, m - it["h"] / 2, "start") if s == "r" else (m, base - it["h"], "middle") if s == "t" else (m, base, "middle"); b = ""
        if it.get("tag"):
            x0 = x - it["w"] if s == "l" else x if s == "r" else x - it["w"] / 2; z = f'<rect class="tag" x="{x0:.1f}" y="{y:.1f}" width="{it["w"]:.1f}" height="{it["h"]}" rx="5"/>'; v = y
            if self.darts and it["to"] > 0:                                      # the shape itself points to the pin, as on the drawing
                x1, y1, t = x0 + it["w"], y + it["h"], 8; C = {"l": [(x0, y), (x1, y), (x1 + t, (y + y1) / 2), (x1, y1), (x0, y1)], "r": [(x1, y), (x1, y1), (x0, y1), (x0 - t, (y + y1) / 2), (x0, y)], "t": [(x0, y), (x1, y), (x1, y1), ((x0 + x1) / 2 + 9, y1), ((x0 + x1) / 2, y1 + t), ((x0 + x1) / 2 - 9, y1), (x0, y1)], "b": [(x0, y1), (x1, y1), (x1, y), ((x0 + x1) / 2 + 9, y), ((x0 + x1) / 2, y - t), ((x0 + x1) / 2 - 9, y), (x0, y)]}[s]; z = '<path class="tag" stroke-linejoin="round" d="M' + "L".join(f"{u:.1f} {w:.1f}" for u, w in C) + 'z"/>'
            for i, L in enumerate(it["lines"]):
                v += 16 if L[0][1] == "flag" else 13; z += f'<text class="{L[0][1]}" x="{x0 + it["w"] / 2:.1f}" y="{v:.1f}" font-size="{L[0][2]}" font-weight="{L[0][3]}" text-anchor="middle">{escape(L[0][0])}</text>'
            return f'<g class="port t-{it["tag"]}" data-n="{escape(it["net"])}">{z}</g>'
        first = width(it["lines"][0][0][0], ROLE); out = ""
        if it["nr"]:
            b = badge(x + 9 if an == "start" else x - first - 13 if an == "end" else x - first / 2 - 2, y + 8.5, it["nr"])
        for i, L in enumerate(it["lines"]):
            dx = (22 if an == "start" else 11 if an == "middle" else 0) if it["nr"] and i == 0 else 0; v = y + (12.5 + 16 * i - (1 if i == len(it["lines"]) - 1 else 0) if it["major"] else 10.5 + 14 * i)
            out += f'<text x="{x + dx:.1f}" y="{v:.1f}" text-anchor="{an}">' + "".join(f'<tspan class="{cl}" font-size="{fs}" font-weight="{fw}"{" dx=" + chr(34) + "5" + chr(34) if j else ""}>{escape(t)}</tspan>' for j, (t, cl, fs, fw) in enumerate(L)) + "</text>"
        w = it["w"]; x0 = x - w if an == "end" else x if an == "start" else x - w / 2; return f'<g class="call words" data-r="{it["q"]}"><rect class="hit" x="{x0 - 3:.1f}" y="{y - 3:.1f}" width="{w + 6:.1f}" height="{it["h"] + 6}"/>{b}{out}</g>'

    def rim(self, face, title, used, legend, rear, A, k, tx, ty, hint, more, rest=()):
        """the line above the picture, the colours below it, the place on the card. What stands elsewhere on the card is told in the text of the page (elsewhere)"""
        c = self.c; cw, ch = c["w"] / 100, c["h"] / 100; lw = 122; f = lw / cw; lh = ch * f; lx, ly = W - lw - EDGE, H - LOW + (LOW - lh) / 2 + 2; x = EDGE + 2; lim = lx - 78 - x
        self.elsewhere = [q.rstrip(".") for q in [*(f"{place}: {span(refs.split())} {words.replace('|', ' ')}" if place else words for place, refs, words in more), *rest]]
        out = [f'<text class="role" x="{EDGE + 2}" y="19" font-size="14.5" font-weight="700">{escape(title)}</text>' + (f'<text class="lg" x="{W - EDGE}" y="19" font-size="12" text-anchor="end">{hint}</text>' if hint else "")]
        row = [(q, legend.get(q, words)) for q, words in (*HUES, ("sigb", "сигнал"), ("sigc", "сигнал"), ("deep", "внутри платы"), ("zero", "земля, 0 В"), ("tp", "TP: место для измерения"), ("rear", "с лицевой стороны" if face else "на обороте"), ("dnp", "пустое место"), ("else", "другие детали карты"))]; row = [(q, w) for q, w in row if w and (q in used or q == "rear" and rear or q == "dnp" and self.empty or q == "else")]; size = lambda q: 23 + width(q[1], 12, 400); L = [[]]
        for q in row:                                                            # one row, or two
            if L[-1] and sum(size(z) + 16 for z in L[-1]) + size(q) > lim:
                if q[0] == "else" and len(L) == 2:
                    continue
                L.append([])
            L[-1].append(q)
        len(L) > 2 and print(self.key, "too many colours below the picture", file=sys.stderr)
        for j, Q in enumerate(L):
            u, y = x, H - LOW + 28 + (20 * j - 10 * (len(L) - 1))
            for q, words in Q:
                i = f'<circle class="ring" cx="{u + 8:.1f}" cy="{y}" r="5"/>' if q == "tp" else f'<path class="gndm" d="M{u + 3:.1f} {y - 3}h11l-5.5 6.6z"/>' if q == "zero" else f'<rect class="rearl" x="{u:.1f}" y="{y - 5.5}" width="17" height="11" rx="2"/>' if q == "rear" else f'<rect class="dnpl" x="{u:.1f}" y="{y - 5.5}" width="17" height="11" rx="2"/>' if q == "dnp" else f'<rect class="elsel" x="{u:.1f}" y="{y - 5.5}" width="17" height="11" rx="1.5"/>' if q == "else" else f'<path class="huel deep" d="M{u - 1:.1f} {y}h20"/>' if q == "deep" else f'<path class="huel t-{q}" d="M{u:.1f} {y}h17"/>'; out.append(f'{i}<text class="lg" x="{u + 23:.1f}" y="{y + 4.2:.1f}" font-size="12">{words}</text>'); u += size((q, words)) + 16
        a0, b0, a1, b1 = max(0, (A[0] - tx) / k), max(0, (A[1] - ty) / k), min(cw, (A[2] - tx) / k), min(ch, (A[3] - ty) / k)
        out.append(f'<g class="loc"><rect class="lb" x="{lx}" y="{ly:.1f}" width="{lw}" height="{lh:.1f}" rx="2"/><path class="lp" d="{"".join(f"M{lx + q[0] / 100 * f:.1f} {ly + q[1] / 100 * f:.1f}h{(q[2] - q[0]) / 100 * f:.1f}v{(q[3] - q[1]) / 100 * f:.1f}h{(q[0] - q[2]) / 100 * f:.1f}z" for r, b, *q in c["parts"] if b == face and r != "J101" and min(q[2] - q[0], q[3] - q[1]) > 210)}M{lx + 2} {ly + lh - 2.6:.1f}h{lw - 4}v1.6h{4 - lw}z"/><rect class="lv" x="{lx + a0 * f:.1f}" y="{ly + b0 * f:.1f}" width="{(a1 - a0) * f:.1f}" height="{(b1 - b0) * f:.1f}"/>' + "".join(f'<text class="lg" x="{lx - 9}" y="{ly + lh / 2 + v:.1f}" font-size="12" text-anchor="end">{t}</text>' for t, v in (("место", -3), ("на карте", 12))) + "</g>")
        return "".join(out)
