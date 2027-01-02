"""Planned drawings of the schematic: real KiCad symbols on places chosen by hand, one whole circuit on one sheet.
Every drawing is compared with the netlist: a wire that joins different nets, a pin that hangs, a net drawn in two pieces without a name stop the build.
Units are steps of the KiCad grid (1.27 mm); in the picture one step is ten units.

    s = Sheet("aon", 100, 60)
    s.part("C107", 20, 33, "v", "r", "Запас на входе")           a small part: middle, direction, side of its words, its work
    s.chip("U103", 36, 16, 18, 20, l="VIN@8 EN@12", ...)          a chip: corner, size, pins by side with their offset
    s.wire("D104.1", (36, None), main=1)                          None keeps the coordinate; main = the way of the power, thick
    s.gnd("C107.2"), s.port("U103.SW", "текст", "r")
directions: resistors, capacitors, coils v = pin 1 above, v- below, h = pin 1 left, h- right; diodes r l u d = where the current goes"""
import collections
import json
import re
from html import escape
from pathlib import Path

from kicad import arc, turn

W = json.loads((Path(__file__).resolve().parent / "font/widths.json").read_text())
K, ROLE, CODE, PIN, NUM, CAP = 10, 1.85, 1.65, 1.6, 1.3, 1.95                     # text sizes in steps
RUS = {"p": "пФ", "n": "нФ", "u": "мкФ"}
WAYS = dict(v=0, h=90) | {"v-": 180, "h-": 270}
DIODE = dict(l=0, d=90, r=180, u=270)


def pin_numbers(L):
    """20 21 22 24 -> 20–22, 24"""
    L = sorted(L, key=lambda q: (not q.isdigit(), int(q) if q.isdigit() else 0, q)); out = []
    for q in L:
        if out and q.isdigit() and out[-1][-1].isdigit() and int(q) == int(out[-1][-1]) + 1:
            out[-1].append(q)
        else:
            out.append([q])
    return ", ".join(r[0] if len(r) == 1 else f"{r[0]}, {r[1]}" if len(r) == 2 else f"{r[0]}–{r[-1]}" for r in out)


def width(s, size, bold=600):
    t = W[str(bold)]; return sum(t.get(c, .62) for c in s) * size


def num(v):
    return f"{round(v * K, 1):g}"


def xy(p):
    return f"{num(p[0])} {num(p[1])}"


def short(v):
    """only the size: the voltage and the tolerance stand on the card of the part"""
    q = value(v); m = re.match(r"[\d,]+ (?:мкФ|нФ|пФ|мкГн|кОм|мОм|МОм|Ом)", q); return m[0] if m else q


def value(v):
    """'2.2u 100V' -> '2,2 мкФ 100 В', '24.9k 0.1%' -> '24,9 кОм 0,1 %'"""
    special = {"green": "зелёный", "red": "красный", "WD off": "перемычка", "10k NTC": "10 кОм", "12V": "12 В", "100u poly": "100 мкФ", "1A 63V": "1 А, 63 В", "DIMM-288 card edge": "край карты"}
    if v in special:
        return special[v]
    p = v.split(); m = re.fullmatch(r"([\d.]+)(uH|[pnukMm]|R|)", p[0])
    if not m:
        return v
    unit = {"uH": "мкГн", "k": "кОм", "M": "МОм", "m": "мОм", "R": "Ом", "": "Ом"}.get(m[2]) or RUS[m[2]]
    rest = " ".join(x for x in p[1:]); rest = re.sub(r"([\d.]+)V\b", r"\1 В", re.sub(r"([\d.]+)A\b", r"\1 А", rest)).replace("%", " %").replace(".", ",")
    return f"{m[1].replace('.', ',')} {unit}" + (f" {rest}" if rest else "")


from pins import PINS                                                          # noqa: E402


class Sheet:
    lib = pins_of = nets_of = None                                               # set by the build: Lib, {(ref, pin): net}, {net: pins}
    tone = staticmethod(lambda net: "sig")

    def __init__(self, key, w, h, say=None, num=None, low=1):
        """low: all heights of the sheet are taken so many times smaller, the parts and the letters keep their size"""
        self.low = low; h = h * low; self.key, self.w, self.h = key, w, h; self.works, self.steps = say or {}, num or {}; self.parts, self.wires, self.labels, self.texts, self.solid = [], [], [], [], []
        self.pin, self.lead, self.under, self.over, self.err, self.skipped, self.refs, self.free = {}, [], [], [], [], set(), [], []; self.ports = []

    # ---- words
    def text(self, x, y, s, size=CODE, cls="", a="start", bold=400, turn=0, free=0):
        """free: this text may stand on lines, it is not checked"""
        w = width(s, size, bold if str(bold) in W else 600); x0 = x - {"start": 0, "middle": w / 2, "end": w}[a]
        box = [x0, y - size * .76, x0 + w, y + size * .2] if not turn else [x - size * .76, y - w / 2, x + size * .2, y + w / 2]
        if not free:
            self.texts.append((box, s))
        rot = f' transform="rotate({turn} {xy((x, y))})"' if turn else ""
        return f'<text x="{num(x)}" y="{num(y)}" class="{cls}" text-anchor="{a}" font-size="{num(size)}" font-weight="{bold}"{rot}>{escape(s)}</text>'

    def words(self, x, y, lines, side, step=1.95):
        """lines [(text, class, size, bold)] beside a point: r and l are centred on its height, t ends above, b begins below"""
        n = len(lines); top = {"r": y - (n - 1) * step / 2, "l": y - (n - 1) * step / 2, "t": y - (n - 1) * step, "b": y}[side]
        return "".join(self.text(x, top + i * step + (size * .35 if side in "rl" else 0 if side == "t" else size * .76), s, size, c, {"r": "start", "l": "end"}.get(side, "middle"), b) for i, (s, c, size, b) in enumerate(lines))

    def say(self, ref, role, val, split=0):
        v = short(self.lib.part[ref][1]) if val is None else val
        code = [(ref, "code", CODE, 600), (v, "code", CODE, 400)] if split and v else [(f"{ref} · {v}" if v else ref, "code", CODE, 400)]
        return [(t, "role", ROLE, 600) for t in role.split("|") if t] + code

    # ---- points
    def at(self, p, last=None):
        if isinstance(p, str):
            if p not in self.pin:
                raise SystemExit(f"{self.key}: no pin {p}")
            return self.pin[p]
        x, y = p; return (last[0] if x is None else x, last[1] if y is None else round(y * self.low, 3))

    def put(self, ref, pins, name):
        """the ends of the pins: by number and by name"""
        for p, a in pins:
            self.pin[f"{ref}.{p['num']}"] = a; n = p["name"].replace("~{", "").replace("}", "")
            if n and n != "~":
                self.pin.setdefault(f"{ref}.{n}", a)

    # ---- things on the sheet
    def part(self, ref, x, y, d="v", side="r", role=None, val=None, unit=None, mir=0, split=0, gap=0, dx=0, dy=0, show=None, hold=""):
        """a small part with the symbol of the schematic. show: how its number is written, when it is not its name. hold: the pin that keeps its place when the sheet is made lower"""
        role = self.works.get(ref, "") if role is None else role; self.said = {**getattr(self, "said", {}), ref: role or getattr(self, "said", {}).get(ref, "")}; lib, _ = self.lib.part[ref]; sym = self.lib.sym[lib]; unit = unit or min(sym); shapes, pins = sym[unit]; rot = DIODE[d] if lib.startswith(("Device:D", "Device:LED")) else WAYS.get(d, d if isinstance(d, int) else 0)
        if self.low != 1:                                                        # its end on a signal keeps the place on the wire, the end on the ground or on the supply moves
            N = [(turn(p["at"], rot, mir)[1], p["num"], self.net(ref, p["num"]).split("/")[-1]) for p in pins if p["kind"] != "no_connect"]; E = [q for q, n, _ in N if n == hold] or [q for q, _, n in N if n not in ("GND", "+3V3_AON")] or [q for q, _, n in N if n != "GND"]; y = (y + E[0]) * self.low - E[0] if len(E) == 1 else y * self.low
        f = lambda p: (round(x + turn(p, rot, mir)[0], 3), round(y + turn(p, rot, mir)[1], 3)); body = []; box = [1e9, 1e9, -1e9, -1e9]

        def grow(p, r=0):
            box[0] = min(box[0], p[0] - r); box[1] = min(box[1], p[1] - r); box[2] = max(box[2], p[0] + r); box[3] = max(box[3], p[1] + r)
        for s in shapes:
            kind, P, w, fill = s[0], [f(q) for q in s[1]], s[2], s[3]; c = f"s{w}{' f' if fill == 'o' else ' g' if fill == 'b' else ''}"
            for q in P:
                grow(q, s[4] if kind == "circle" else 0)
            if kind == "rect":
                (a, b), (u, v) = P; body.append(f'<rect class="{c}" x="{num(min(a, u))}" y="{num(min(b, v))}" width="{num(abs(u - a))}" height="{num(abs(v - b))}"/>')
            elif kind == "line":
                body.append(f'<path class="{c}" d="M{"L".join(map(xy, P))}"/>')
            elif kind == "circle":
                body.append(f'<circle class="{c}" cx="{num(P[0][0])}" cy="{num(P[0][1])}" r="{num(s[4])}"/>')
            else:
                q = arc(*P); body.append(f'<path class="{c}" d="M{xy(P[0])}A{num(q[0])} {num(q[0])} 0 {q[1]} {q[2]} {xy(P[2])}"/>')
        ends = [(p, f(p["at"])) for p in pins if not (p["hide"] and p["kind"] == "no_connect")]; self.put(ref, ends, 1)
        for p in pins:
            self.lead.append((ref, p["num"], f(p["at"]), f(p["end"])))
        bx = {"r": box[2] + .7 + gap, "l": box[0] - .7 - gap}.get(side, (box[0] + box[2]) / 2); low = max((a[1] for _, a in ends), default=0); by = {"t": box[1] - .7 - gap, "b": (low + 2.3 if low > box[3] + .5 else box[3] + .7) + gap}.get(side, (box[1] + box[3]) / 2); n0 = len(self.texts)
        L = (self.say(show or ref, role, val, split) if show is None else self.say2(ref, show, role, val, split)) if side else []; t = self.words(bx + dx, by + dy, L, side) if side else ""
        if side and ref in self.steps:
            a = self.texts[n0][0]; t += self.badge(a[0] - 1.25, (a[1] + a[3]) / 2 - .05, self.steps[ref])
        hit = self.hull(box, n0); self.solid.append((box, ref)); self.parts.append((ref, hit, "".join(body), t, lib.split(":")[1] + (" dnp" if "DNP" in self.lib.part[ref][1] else "")))

    def fet(self, ref, like, unit, x, y, d, mir=0):
        """a transistor inside a chip, drawn with the symbol of one that stands on the card -> where its pins are"""
        y *= self.low; shapes, pins = self.lib.sym[self.lib.part[like][0]][unit]; rot = WAYS.get(d, 0); f = lambda p: (round(x + turn(p, rot, mir)[0], 3), round(y + turn(p, rot, mir)[1], 3)); out = []
        for s in shapes:
            P = [f(q) for q in s[1]]; c = f"s{s[2]}{' f' if s[3] == 'o' else ' g' if s[3] == 'b' else ''}"
            out.append(f'<circle class="{c}" cx="{num(P[0][0])}" cy="{num(P[0][1])}" r="{num(s[4])}"/>' if s[0] == "circle" else f'<path class="{c}" d="M{"L".join(map(xy, P))}"/>')
        self.inner = getattr(self, "inner", []); self.inner.append(f'<g class="fet" data-r="{ref}">{"".join(out)}' + "".join(f'<path class="s1" d="M{xy(f(p["at"]))}L{xy(f(p["end"]))}"/>' for p in pins if not p["hide"]) + "</g>"); return {p["num"]: f(p["at"]) for p in pins} | {p["num"] + "e": f(p["end"]) for p in pins}

    def second(self, ref, like, xn, xu, xl, y, yl, low, cmd=1):
        """two transistors inside a chip with the signs of a pair that stands on the card: one on the way of the power, one from the same wire (at xn) to the ground below"""
        y, yl, low = (q * self.low for q in (y, yl, low)); (a, ta), (b, tb) = self.sides(ref, y); k = self.low; up = self.fet(ref, like, 1, xu, (y - 2) / k, "h-"); dn = self.fet(ref, like, 2, xl, yl / k, "v", 1)
        self._in(ref, [(ta, a, up["1e"][0], y), (tb, up["7e"][0], b, y)], [((xn, y), dn["5"]), (dn["3"], (xn, low))], None, [], ()); self.inner.append(f'<g class="net t-{ta}"><circle class="dot" cx="{num(xn)}" cy="{num(y)}" r="4.2"/></g>')
        for (x, v), (c, d) in ((up["2"], (0, 1)), (dn["4"], (-1, 0))) if cmd else ():      # the commands come to them too
            self.inner.append(f'<path class="cmd" d="M{xy((x + c * .9, v + d * .9))}L{xy((x - c * .8 - d * .85, v - d * .8 - c * .85))}L{xy((x - c * .8 + d * .85, v - d * .8 + c * .85))}z"/>')

    def badge(self, x, y, n):
        """the number of a step"""
        self.solid.append(([x - .9, y - .9, x + .9, y + .9], f"шаг {n}")); return f'<g class="num"><circle cx="{num(x)}" cy="{num(y)}" r="9"/><text x="{num(x)}" y="{num(y + .44)}" font-size="12.5" font-weight="700" text-anchor="middle">{n}</text></g>'

    def say2(self, ref, show, role, val, split):
        v = short(self.lib.part[ref][1]) if val is None else val; return [(t, "role", ROLE, 600) for t in role.split("|") if t] + [(f"{show} · {v}" if v else show, "code", CODE, 400)]

    def hull(self, box, n0):
        b = list(box)
        for q, _ in self.texts[n0:]:
            b = [min(b[0], q[0]), min(b[1], q[1]), max(b[2], q[2]), max(b[3], q[3])]
        return b

    def chip(self, ref, x, y, w, h, l="", r="", t="", b="", role=None, val=None, unit=None, title=None, partial=0, pale="", show=None, nums=1, brief=0, knife=""):
        """a chip: its pins with the names and numbers of the schematic, the spacing is ours. title: height of the first line from the top. brief: no words at the pins. knife: pins whose line goes on inside the chip, to a switch"""
        y *= self.low; h *= self.low; role = self.works.get(ref, "") if role is None else role; self.said = {**getattr(self, "said", {}), ref: role or getattr(self, "said", {}).get(ref, "")}; lib, _ = self.lib.part[ref]; sym = self.lib.sym[lib]; unit = unit or min(sym); _, pins = sym[unit]; clean = lambda n: n.replace("~{", "").replace("}", ""); left = {p["num"]: p for p in pins if p["kind"] != "no_connect"}
        body = f'<rect class="body" x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" rx="3"/>'; out = []; n0 = len(self.texts)
        for side, L in zip("lrtb", (l, r, t, b)):
            for q in L.split():
                name, off = q.rsplit("@", 1); off, _, show1 = off.partition(":"); off = float(off) * (self.low if side in "lr" else 1); p = next((p for p in left.values() if (p["num"] == name[1:] if name[0] == "#" else clean(p["name"]) == name) and not p["hide"]), None)
                if p is None:
                    raise SystemExit(f"{self.key}: {ref} has no pin {name} (left: {[clean(k['name']) for k in left.values()]})")
                same = [k for k in left.values() if k["at"] == p["at"]]; a, e = {"l": ((x - 2, y + off), (x, y + off)), "r": ((x + w + 2, y + off), (x + w, y + off)), "t": ((x + off, y - 2), (x + off, y)), "b": ((x + off, y + h + 2), (x + off, y + h))}[side]; a = tuple(round(v, 3) for v in a)
                for k in same:
                    self.pin[f"{ref}.{k['num']}"] = a; self.lead.append((ref, k["num"], a, e)); left.pop(k["num"])
                self.pin.setdefault(f"{ref}.{clean(p['name'])}", a); over = " ov" if p["name"].startswith("~{") else ""; n = clean(p["name"]) if show1[:1] == "=" else show1.replace("_", " ") or clean(p["name"])
                word = show1[1:].replace("_", " ") if show1[:1] == "=" else "" if show1 or brief else PINS.get(ref, {}).get(n, "")
                if word and side in "lr":                                        # what the pin does, under it its name in the schematic
                    bx, an = (x + .7, "start") if side == "l" else (x + w - .7, "end"); far = n in knife.split(); out.append(self.text(bx, y + off - (.75 if far else .2), word, PIN, "pw", an, 500)); out.append(self.text(bx, y + off + (1.85 if far else 1.35), n, PIN * .84, "pn lat" + over, an, 400)); nx, ny, na = (x - .35, y + off - .62, "end") if side == "l" else (x + w + .35, y + off - .62, "start")
                elif word:                                                       # beside its line when the line goes on inside the chip
                    far = n in knife.split(); qx, qa = (x + off + .8, "start") if far else (x + off, "middle"); out.append(self.text(qx, y + 1.75 if side == "t" else y + h - 2.1, word, PIN, "pw", qa, 500)); out.append(self.text(qx, y + 3.25 if side == "t" else y + h - .65, n, PIN * .84, "pn lat" + over, qa, 400)); nx, ny, na = x + off + .35, y - .5 if side == "t" else y + h + 1.45, "start"
                elif side in "lr":
                    out.append(self.text(x + .7 if side == "l" else x + w - .7, y + off + PIN * .36, n, PIN, "pn" + over, "start" if side == "l" else "end", 500)); nx, ny, na = (x - .35, y + off - .62, "end") if side == "l" else (x + w + .35, y + off - .62, "start")
                else:
                    out.append(self.text(x + off, y + 1.75 if side == "t" else y + h - .7, n, PIN, "pn" + over, "middle", 500)); nx, ny, na = x + off + .35, y - .5 if side == "t" else y + h + 1.45, "start"
                if nums:
                    out.append(self.text(nx, ny, pin_numbers([k["num"] for k in same]), NUM, "nn", na, 400))
        rest = [clean(p["name"]) for p in left.values() if not self.net(ref, p["num"]).startswith("unconnected-")]
        if rest and not partial:
            self.err.append(f"{ref}: pins not on the sheet {rest}")
        v = short(self.lib.part[ref][1]) if val is None else val; L = [(t, "role", ROLE, 600) for t in role.split("|") if t] + [(show or ref, "code", CODE, 600)] + ([(v, "code", CODE, 400)] if v else [])
        ty = y + (title * self.low if isinstance(title, (int, float)) else h / 2 - (len(L) - 1) * .98)
        if title == "t":
            L = [(t, "role", ROLE, 600) for t in role.split("|") if t] + [(f"{show or ref} · {v}" if v else show or ref, "code", CODE, 400)]; ty = y - .9 - (len(L) - 1) * 1.95 - CODE * .35
        if title == "":                                                          # its name stands beside it
            L, ty = [], y
        n1 = len(self.texts); out.append("".join(self.text(x + w / 2, ty + i * 1.95 + size * .35, s, size, c, "middle", bold) for i, (s, c, size, bold) in enumerate(L)))
        if ref in self.steps:
            a = self.texts[n1][0]; out.append(self.badge(a[0] - 1.25, (a[1] + a[3]) / 2 - .05, self.steps[ref]))
        self.solid.append(([x, y, x + w, y + h], ref)); self.parts.append((ref, [x, y, x + w, y + h], body, "".join(out), "chip" + (" cut" if partial else "") + pale))

    def skip(self, *pins):
        """pins whose wire is on another page: a small open end"""
        for p in pins:
            ref, n = p.rsplit(".", 1); self.skipped.add((ref, n)); x, y = self.at(p); self.over.append(f'<circle class="open" cx="{num(x)}" cy="{num(y)}" r="3"/>')

    def net(self, ref, pin):
        return self.pins_of.get((ref, pin), "unconnected-")

    def wire(self, *P, main=0):
        pts = []
        for p in P:
            q = self.at(p, pts[-1] if pts else None)
            if pts and q[0] != pts[-1][0] and q[1] != pts[-1][1]:
                raise SystemExit(f"{self.key}: wire {P} is not straight at {pts[-1]} -> {q}")
            if not pts or q != pts[-1]:
                pts.append(q)
        self.wires.append((pts, main))

    def gnd(self, *P):
        for p in P:
            x, y = self.at(p); self.labels.append(((x, y), "GND")); self.over.append(f'<path class="gnd" d="M{xy((x, y))}V{num(y + .8)}M{xy((x - 1, y + .8))}H{num(x + 1)}L{xy((x, y + 1.8))}z"/>'); self.solid.append(([x - .95, y + .7, x + .95, y + 1.9], "земля"))

    def vcc(self, p, words="3,3 В", net="+3V3_AON"):
        """a supply above a pin: a short bar with its name, the same supply everywhere on the card"""
        x, y = self.at(p); net = self.full(net); self.labels.append(((x, y), net)); n0 = len(self.texts); t = self.text(x, y - 1.5, words, CODE, "pt", "middle", 600)
        self.over.append(f'<g class="rail t-{self.tone(net)}" data-n="{escape(net)}"><path d="M{xy((x, y))}V{num(y - .9)}M{xy((x - 1.7, y - .9))}H{num(x + 1.7)}"/>{t}</g>'); self.solid.append(([x - 1.7, y - 1.1, x + 1.7, y - .7], words))

    def port(self, p, words, side="r", net="", sub="", to="", big=0, step=0, inn=0, both=0):
        """a wire that comes from or goes to another sheet: what it is, and under it from where or what for. both: the words go both ways"""
        x, y = self.at(p); net = self.full(net); self.ports.append((words, net, sub, {"l": -1 if inn else 1, "r": 1 if inn else -1}.get(side, 0))); size = CAP + .15 if big else CAP; w = max(width(t, size) for t in words.split("|")) + 1.9; h = 2.1 * len(words.split("|")) + 1; n0 = len(self.texts)
        x0 = {"r": x + .9 * both, "l": x - w - .8 - .1 * both}.get(side, x - w / 2); y0 = {"t": y - h, "b": y}.get(side, y - h / 2); tip = .8 if side in "rl" else 0
        if both:
            d = f"M{xy((x0 - .9, y))}L{xy((x0, y0))}H{num(x0 + w)}L{xy((x0 + w + .9, y))}L{xy((x0 + w, y0 + h))}H{num(x0)}z"
        elif side == "r" and inn:                                                  # it comes from the right: the tip looks at the wire
            x0 = x; d = f"M{xy((x, y))}L{xy((x + .8, y0))}H{num(x + w + .8)}V{num(y0 + h)}H{num(x + .8)}z"
        elif side == "r":
            d = f"M{xy((x, y0))}H{num(x + w)}L{xy((x + w + .9, y))}L{xy((x + w, y0 + h))}H{num(x)}z"
        elif side == "l" and inn:                                                # it goes out to the left: the tip looks away from the wire
            x0 = x - w; d = f"M{xy((x, y0))}H{num(x0)}L{xy((x0 - .9, y))}L{xy((x0, y0 + h))}H{num(x)}z"
        elif side == "l":
            d = f"M{xy((x, y))}L{xy((x - .8, y0))}H{num(x0)}V{num(y0 + h)}H{num(x - .8)}z"
        else:
            d = f"M{xy((x0, y0))}h{num(w)}v{num(h)}h{num(-w)}z"
        tx = {"r": x + w / 2 + .8 * inn, "l": x - .8 * (not inn) - w / 2}.get(side, x) if not both else x0 + w / 2; t = "".join(self.text(tx, y0 + .5 + 2.1 * i + 1.05 + size * .35, s, size, "pt", "middle", 600) for i, s in enumerate(words.split("|")))
        for i, s in enumerate(sub.split("|") if sub else []):
            t += self.text(x0 if side == "r" else x0 + w if side == "l" else x, (y0 + h + 1.5 + 1.75 * i) if side != "t" else y0 - .6 - 1.75 * (len(sub.split("|")) - 1 - i), s, CODE, "psub", "start" if side == "r" else "end" if side == "l" else "middle", 400) if side not in "r" else self.text(x, y0 + h + 1.5 + 1.75 * i, s, CODE, "psub", "start", 400)
        if step:
            t += self.badge(x0 + w / 2 + (.4 if side == "r" else 0), y0 - 1.5, step)
        self.labels.append(((x, y), net)); bx = x0 - tip * (side == "l" and inn); box = self.hull([bx, y0, bx + w + tip, y0 + h], n0); self.solid.append(([bx, y0, bx + w + tip, y0 + h], words)); link = f' data-to="{to}"' if to else ""
        self.over.append(f'<g class="port t-{self.tone(net)}{" go" if to else ""}" data-n="{escape(net)}"{link}><rect class="hit" x="{num(box[0])}" y="{num(box[1])}" width="{num(box[2] - box[0])}" height="{num(box[3] - box[1])}"/><path class="tag" d="{d}"/>{t}</g>')

    def full(self, net):
        """+5V, PG_IN, U103.SW -> the name in the netlist"""
        if "." in net:
            ref, n = net.rsplit(".", 1)
            if ref in self.lib.part:
                n = next((q["num"] for _, P in self.lib.sym[self.lib.part[ref][0]].values() for q in P if n in (q["num"], q["name"].replace("~{", "").replace("}", ""))), n); return self.pins_of[ref, n]
        L = [n for n in self.nets_of if n == net or n.split("/")[-1] == net]
        if len(L) != 1:
            raise SystemExit(f"{self.key}: net {net!r} -> {L}")
        return L[0]

    def note(self, x, y, s, a="start", cls="note", size=CODE, bold=400, step=1.85, free=0):
        y *= self.low
        for i, t in enumerate(s.split("|")):
            self.over.append(self.text(x, y + i * step, t, size, cls, a, bold, free=free))

    def words2(self, x, y, role, code, a="start"):
        """what a part does and under it its number: for a part whose words stand away from it"""
        self.note(x, y, role, a, "role", ROLE, 600, 1.95); self.note(x, y + 1.95 * (role.count("|") + 1) / self.low, code, a, "code")

    def sides(self, ref, y):
        """the pins of a chip at this height: [(edge of the chip, colour of the net)] from left to right"""
        return sorted({(e[0], self.tone(self.net(r, n))) for r, n, _, e in self.lead if r == ref and abs(e[1] - y) < .01})

    def _in(self, ref, main, thin, lever, open_, dots, ghost=()):
        """the inside of a chip: thick pieces [(tone, x0, x1, y)], thin lines, the closed lever, the open one, the contacts as rings, the other place of the lever"""
        L = lambda *P: "M" + "L".join(map(xy, P)); self.inner = getattr(self, "inner", [])
        self.inner.append(f'<g class="inside" data-r="{ref}">' + "".join(f'<path d="{L(*P)}"/>' for P in thin) + "".join(f'<path class="main t-{q}" d="{L((a, y), (b, y))}"/>' for q, a, b, y in main) + "".join(f'<path class="ghost" d="{L(*P)}"/>' for P in ghost) + "".join(f'<circle cx="{num(p)}" cy="{num(q)}" r="5.5"/>' for p, q in dots) + (f'<path class="knife m" d="{L(*lever)}"/>' if lever else "") + "".join(f'<path class="knife" d="{L(*P)}"/>' for P in open_) + "</g>")

    def knives(self, ref, xa, xc, y, low):
        """what is inside a converter: a lever that joins the choke (xc, on the right) now with the supply (xa), now with the ground below it"""
        y *= self.low; low *= self.low; (xl, tl), (xr, tr) = self.sides(ref, y); m = y + 3.4
        self._in(ref, [(tl, xl, xa, y), (tr, xc, xr, y)], [((xa, m), (xa, low))], ((xc, y), (xa, y)), [], ((xa, y), (xc, y), (xa, m)), [((xc, y), (xa, m))])

    def knives3(self, ref, xn, xa, xb, y, y0, y1, low):
        """two switches of one chip: one on the way of the power, now closed; the other from the same wire (at xn) to the ground below, now open"""
        y, y0, y1, low = (q * self.low for q in (y, y0, y1, low)); (xl, tl), (xr, tr) = self.sides(ref, y)
        self._in(ref, [(tl, xl, xa, y), (tr, xb, xr, y)], [((xn, y), (xn, y0)), ((xn, y1), (xn, low))], ((xa, y), (xb, y)), [((xn, y1), (xn + 1.9, y0 + .5))], ((xa, y), (xb, y), (xn, y0), (xn, y1)))

    def through(self, ref, xm, y):
        """the power goes straight through a chip: what stands on its way is told in words only"""
        y *= self.low; (xl, tl), (xr, tr) = self.sides(ref, y); self._in(ref, [(tl, xl, xm, y), (tr, xm, xr, y)], [], None, [], ())

    def tints(self, x, y, *Q):
        """the colours of the current in words: [(net, word)]"""
        y *= self.low
        for n, t in Q:
            self.over.append(f'<path class="keyw t-{self.tone(n)}" d="M{num(x - 1.4)} {num(y)}H{num(x + 1.4)}"/>' + self.text(x + 2.2, y + .6, t, CODE, "note", "start", 400)); x += width(t, CODE, 400) + 5.9

    def knives2(self, ref, xc, xb, y, low):
        """the same the other way round: the choke comes from the left (xc), the lever joins it with the output (xb) or with the ground below"""
        y *= self.low; low *= self.low; (xl, tl), (xr, tr) = self.sides(ref, y); m = y + 3.4
        self._in(ref, [(tl, xl, xc, y), (tr, xb, xr, y)], [((xb, m), (xb, low))], ((xc, y), (xb, y)), [], ((xc, y), (xb, y), (xb, m)), [((xc, y), (xb, m))])

    def knife(self, ref, x0, x1, y, open=0, click=0):
        """one switch inside a chip on the way of the power. open: the current does not pass. click: it opens and closes all the time"""
        y *= self.low; a, b = (x0 + x1) / 2 - 1.7, (x0 + x1) / 2 + 1.7
        if click:
            (xl, tl), (xr, tr) = self.sides(ref, y); self._in(ref, [(tl, xl, a, y), (tr, b, xr, y)], [], ((a, y), (b - .3, y - 1.7)), [], ((a, y), (b, y)))
        elif open:
            self._in(ref, [], [((x0, y), (a, y)), ((b, y), (x1, y))], None, [((a, y), (b - .5, y - 1.9))], ((a, y), (b, y)))
        else:
            (xl, tl), (xr, tr) = self.sides(ref, y); self._in(ref, [(tl, xl, a, y), (tr, b, xr, y)], [], ((a, y), (b, y)), [], ((a, y), (b, y)))

    def mark(self, x, y, s):
        """a letter on a wire: the same letter stands at the picture of its voltage"""
        y *= self.low; self.solid.append(([x - 1.2, y - 1.2, x + 1.2, y + 1.2], f"точка {s}")); self.over.append(f'<g class="mark"><rect x="{num(x - 1.2)}" y="{num(y - 1.2)}" width="24" height="24" rx="5"/><text x="{num(x)}" y="{num(y + .6)}" font-size="17" font-weight="700" text-anchor="middle">{s}</text></g>')

    def legend(self, x, y, *what, way=1):
        """the signs of this drawing in words"""
        y *= self.low
        for q in (*what, *(["tp"] if any(r[0][:2] == "TP" for r in self.parts) else [])):
            if q == "gnd":
                self.over.append(f'<path class="gnd" d="M{xy((x - 1, y - .5))}H{num(x + 1)}L{xy((x, y + .5))}z"/>'); t = "земля, 0 В"
            elif q == "aon":
                self.over.append(f'<g class="rail t-aon"><path d="M{xy((x, y + .7))}V{num(y - .5)}M{xy((x - 1.3, y - .5))}H{num(x + 1.3)}"/></g>'); t = "3,3 В, есть всегда"
            elif q == "tp":
                self.over.append(f'<circle class="open" cx="{num(x)}" cy="{num(y)}" r="4.5"/>'); t = "TP: место для измерения"
            self.over.append(self.text(x + 2, y + .6, t, CODE, "note", "start", 400)); x += width(t, CODE, 400) + 5.5
        kinds = {r[0].rstrip("0123456789") for r in self.parts}; x += .6
        D = [self.lib.part[r[0]][0] for r in self.parts if r[0][0] == "D" and self.lib.part[r[0]][0] != "Device:LED"]; way = way and any(m for _, m in self.wires)
        if way:
            kinds.add("W")
        if kinds & {"D"} and not D:
            kinds.discard("D")
        if any(r[0][0] == "D" and self.lib.part[r[0]][0] == "Device:LED" for r in self.parts):
            kinds.add("E")
        for k, t in (("C", "конденсатор"), ("R", "резистор"), ("L", "дроссель"), ("D", "диод"), ("E", "светодиод"), ("Q", "транзистор"), ("W", "толстая линия: путь тока")):
            if k not in kinds or x + 2.4 + width(t, CODE, 400) > self.w - 1.5:
                continue
            p = lambda u, v: f"{num(x + u)} {num(y + v)}"
            hook = f'M{p(.35, -.45)}L{p(.35, -.75)}L{p(.7, -.75)}L{p(.7, .75)}L{p(1.05, .75)}L{p(1.05, .45)}' if D and all(q == "Device:D_Schottky" for q in D) else f'M{p(.7, -.75)}L{p(.7, .75)}'
            d = {"W": f'<path class="thick" d="M{p(-1.4, 0)}L{p(1.4, 0)}"/>', "E": f'<path class="s1" d="M{p(-.8, -.75)}L{p(-.8, .75)}L{p(.7, 0)}z M{p(.7, -.75)}L{p(.7, .75)}M{p(-.2, -1)}L{p(.3, -1.6)}M{p(.5, -1)}L{p(1, -1.6)}"/>', "C": f'<path class="s3" d="M{p(-1.1, -.42)}L{p(1.1, -.42)}M{p(-1.1, .42)}L{p(1.1, .42)}"/>', "R": f'<rect class="s1 g" x="{num(x - 1.5)}" y="{num(y - .55)}" width="30" height="11"/>',
                 "L": f'<path class="s1" d="M{p(-1.5, .35)}a5 5 0 0 1 10 0a5 5 0 0 1 10 0a5 5 0 0 1 10 0"/>', "D": f'<path class="s1" d="M{p(-.8, -.75)}L{p(-.8, .75)}L{p(.7, 0)}z {hook}"/>',
                 "Q": f'<circle class="s1" cx="{num(x)}" cy="{num(y)}" r="9"/><path class="s1" d="M{p(-.35, -.5)}L{p(-.35, .5)}M{p(-.35, -.3)}L{p(.4, -.3)}M{p(-.35, .3)}L{p(.4, .3)}"/>'}[k]
            self.over.append(f'<g class="sign">{d}</g>' + self.text(x + 2.2, y + .6, t, CODE, "note", "start", 400)); x += width(t, CODE, 400) + 5.9

    def plate(self, x0, y0, x1, y1, title="", a="start"):
        """a light field under things that belong together, with its name"""
        y0 *= self.low; y1 *= self.low
        t = self.text(x0 + 1.2 if a == "start" else (x0 + x1) / 2, y0 + 2.2, title, CAP, "cap", a, 600) if title else ""; self.under.append(f'<rect class="plate" x="{num(x0)}" y="{num(y0)}" width="{num(x1 - x0)}" height="{num(y1 - y0)}" rx="10"/>{t}')

    def pair(self, x0, y0, x1, y1, inside=""):
        """a thin frame round two switches that work together; inside: the chip that holds them"""
        y0 *= self.low; y1 *= self.low
        g = f'<rect class="pair" x="{num(x0)}" y="{num(y0)}" width="{num(x1 - x0)}" height="{num(y1 - y0)}" rx="8"/>'
        if inside:
            self.inner = getattr(self, "inner", []); self.inner.append(g)
        else:
            self.under.append(g)

    def arrow(self, x, y, d="r", net=""):
        """where the current goes: on the wire itself"""
        y *= self.low
        a = {"r": (1, 0), "l": (-1, 0), "d": (0, 1), "u": (0, -1)}[d]; p = lambda f, s: (x + a[0] * f - a[1] * s, y + a[1] * f + a[0] * s); self.arrows = getattr(self, "arrows", []); self.arrows.append(((x, y), f'M{xy(p(.95, 0))}L{xy(p(-.75, .95))}L{xy(p(-.75, -.95))}z'))

    def wave(self, x, y, kind, net="", w=7, h=2.2):
        """a small picture of the voltage: pulses or a level"""
        y *= self.low
        if kind == "pulses":
            n, d = 3, []; s = w / n
            for i in range(n):
                d.append(f"H{num(x + i * s + s * .35)}V{num(y)}H{num(x + i * s + s * .7)}V{num(y + h)}")
            path = f"M{xy((x, y + h))}" + "".join(d) + f"H{num(x + w)}"
        else:
            path = f"M{xy((x, y + h * .5))}H{num(x + w)}"
        self.over.append(f'<path class="wave t-{self.tone(self.full(net)) if net else "sig"}" d="{path}"/>'); self.solid.append(([x, y, x + w, y + h], "волна"))

    def scope(self, x, y, w, kind, title, words, net="", h=6.5, duty=.14, top=""):
        """what an oscilloscope would draw on this wire: a level or pulses, with its words below; the dashed line is zero"""
        y *= self.low
        c = self.tone(self.full(net)) if net else "sig"; b = y + h - .6; a = y + .8
        if kind == "pulses":
            n = 5; q = w / n; path = f"M{xy((x, b))}" + "".join(f"H{num(x + i * q + q * .4)}V{num(a)}H{num(x + i * q + q * (.4 + duty))}V{num(b)}" for i in range(n)) + f"H{num(x + w)}"
        else:
            v = b - (b - a) * (float(kind) if kind else 1); path = f"M{xy((x, v))}H{num(x + w)}"
        self.over.append(f'<g class="osc t-{c}"><path class="zero" d="M{xy((x, b))}H{num(x + w)}"/><path class="wave" d="{path}"/></g>'); self.solid.append(([x, y, x + w, y + h], title)); self.over.append(self.text(x, y + h + 2.1, title, ROLE, "say", "start", 600)); self.over.append(self.text(x - .6, b + .5, "0", CODE - .15, "note", "end", 400))
        if top:
            self.over.append(self.text(x - .6, a + .6, top, CODE - .15, "note", "end", 400))
        for i, t in enumerate(words.split("|") if words else []):
            self.over.append(self.text(x, y + h + 4.1 + 1.9 * i, t, CODE, "note", "start", 400))

    def scope2(self, x, y, w, a, b, title, words="", net="", h=8, duty=.45, lo=-18, hi=24, now=None):
        """the same with a minus: a wire that jumps between a and b volts (a = b: a level); three marks on the left: hi, 0, lo"""
        y *= self.low
        c = self.tone(self.full(net)) if net else "sig"; v = lambda u: y + .8 + (h - 1.4) * (hi - u) / (hi - lo); n = 5; q = w / n
        path = f"M{xy((x, v(b)))}" + ("".join(f"H{num(x + i * q + q * .3)}V{num(v(a))}H{num(x + i * q + q * (.3 + duty))}V{num(v(b))}" for i in range(n)) if a != b else "") + f"H{num(x + w + (1.6 if now == b else 0))}"; w += 1.6 * (now == b)
        bright = "" if now is None else f"M{xy((x + (n - 1) * q + q * .3, v(b)))}V{num(v(a))}H{num(x + (n - 1) * q + q * (.3 + duty))}" if now == a else f"M{xy((x + (n - 1) * q + q * (.3 + duty), v(a)))}V{num(v(b))}H{num(x + w)}"                     # one piece only: the last one
        self.over.append(f'<g class="osc t-{c}"><path class="zero" d="M{xy((x, v(0)))}H{num(x + w)}"/><path class="wave{" pale" if bright else ""}" d="{path}"/>' + (f'<path class="wave now" d="{bright}"/>' if bright else "") + "</g>"); self.solid.append(([x, y, x + w, y + h], title)); self.over.append(self.text(x, y + h + 2.1, title, ROLE, "say", "start", 600))
        for u in (hi, 0, lo):
            self.over.append(self.text(x - .6, v(u) + .55, str(u).replace("-", "−"), CODE - .15, "say" if u == now else "note", "end", 600 if u == now else 400))
        if now is not None:
            self.over.append(self.text(x + w + .9, v(now) + .55, "сейчас", CODE, "say", "start", 600))
        for i, t in enumerate(words.split("|") if words else []):
            self.over.append(self.text(x, y + h + 4.1 + 1.9 * i, t, CODE, "note", "start", 400))

    def block(self, x, y, w, h, title, words, code="", to="", tone="sig", refs="", z=1.18):
        """one whole page of the atlas as a box of the map. z: its letters are so many times larger than on the other sheets"""
        n0 = len(self.texts); L = title.split("|"); W_ = [q for q in words.split("|") if q]; n = z * (len(L) * 2.5 + len(W_) * 2.05 + (2.1 if code else 0)); yy = y + (h - n) / 2; t = ""
        for s in L:
            t += self.text(x + w / 2, yy + 2 * z, s, 2.15 * z, "bt", "middle", 600); yy += 2.5 * z
        for s in W_:
            t += self.text(x + w / 2, yy + 1.6 * z, s, ROLE * z, "bw", "middle", 400); yy += 2.05 * z
        if code:
            t += self.text(x + w / 2, yy + 1.75 * z, code, CODE * z, "code", "middle", 400)
        self.solid.append(([x, y, x + w, y + h], title)); self.over.append(f'<g class="block t-{tone} go" data-to="{to}"{f" data-r=\"{refs}\"" if refs else ""}><rect class="bb" x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" rx="8"/>{t}</g>')

    def line(self, tone, *P, main=0, arrows=(), dots=()):
        """a line of the map, not checked by the netlist"""
        pts = []
        for p in P:
            x, y = p; pts.append((pts[-1][0] if x is None else x, pts[-1][1] if y is None else y))
        self.free.append((pts, main)); d = "M" + "L".join(map(xy, pts)); self.under.append(f'<g class="net t-{tone}"><path class="{"fat" if main else "thin"}" d="{d}"/>' + "".join(f'<circle class="dot" cx="{num(a)}" cy="{num(b)}" r="{4.6 if main else 3.6}"/>' for a, b in dots) + "".join(f'<path class="arr" d="{self.head(a, b, c)}"/>' for a, b, c in arrows) + "</g>")

    @staticmethod
    def head(x, y, d):
        a = {"r": (1, 0), "l": (-1, 0), "d": (0, 1), "u": (0, -1)}[d]; p = lambda f, s: (x + a[0] * f - a[1] * s, y + a[1] * f + a[0] * s); return f'M{xy(p(.95, 0))}L{xy(p(-.75, .95))}L{xy(p(-.75, -.95))}z'

    def tag(self, x, y, words, tone, side="r", sub="", to="", z=1.12):
        """a port of the map"""
        size = (CAP + .15) * z; L = words.split("|"); w = max(width(q, size) for q in L) + 1.9; h = 2.1 * z * len(L) + 1; y0 = y - h / 2; x0 = x if side == "r" else x - w - .8
        d = f"M{xy((x, y0))}H{num(x + w)}L{xy((x + w + .9, y))}L{xy((x + w, y0 + h))}H{num(x)}z" if side == "r" else f"M{xy((x0, y0))}H{num(x - .8)}L{xy((x, y))}L{xy((x - .8, y0 + h))}H{num(x0)}z"; tx = x0 + w / 2
        t = "".join(self.text(tx, y0 + .5 + z * (2.1 * i + 1.05) + size * .35, q, size, "pt", "middle", 600) for i, q in enumerate(L)) + "".join(self.text(x0 + (0 if side == "r" else w), y0 + h + z * (1.6 + 1.9 * i), q, CODE * z, "psub", "start" if side == "r" else "end", 400) for i, q in enumerate(sub.split("|") if sub else []))
        self.solid.append(([x0, y0, x0 + w + .8, y0 + h], words)); self.over.append(f'<g class="port t-{tone}"><path class="tag" d="{d}"/>{t}</g>')

    # ---- check and picture
    def finish(self):
        pts, up = {}, []; key = lambda p: (round(p[0], 2), round(p[1], 2)); names = collections.defaultdict(list); labs = collections.defaultdict(list)

        def node(p):
            k = key(p)
            if k not in pts:
                pts[k] = len(up); up.append(len(up))
            return pts[k]

        def root(i):
            while up[i] != i:
                up[i] = up[up[i]]; i = up[i]
            return i
        for ref, n, a, _ in self.lead:
            names[node(a)].append((ref, n))
        for p, n in self.labels:
            labs[node(p)].append(n)
        segs = [(a, b, m, i) for i, (P, m) in enumerate(self.wires) for a, b in zip(P, P[1:])]; loose = [(a, b, m, i) for i, (P, m) in enumerate(self.free) for a, b in zip(P, P[1:])]
        for a, b, *_ in segs:
            node(a); node(b)
        for a, b, *_ in segs:
            x0, x1, y0, y1 = min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1])
            for k, i in list(pts.items()):
                if x0 - .01 <= k[0] <= x1 + .01 and y0 - .01 <= k[1] <= y1 + .01:
                    up[root(i)] = root(node(a))
        groups = collections.defaultdict(lambda: ([], [], []))
        for i, L in names.items():
            groups[root(i)][0].extend(L)
        for i, L in labs.items():
            groups[root(i)][1].extend(L)
        for s in segs:
            groups[root(node(s[0]))][2].append(s)
        seen = collections.defaultdict(list); self.nets = {}; out = []
        for g, (pins, lab, S) in groups.items():
            N = {self.net(*p) for p in pins} | set(lab)
            if len(N) != 1:
                self.err.append(f"joined: {sorted(N)} {pins[:6]}"); continue
            n = N.pop(); seen[n].append((pins, lab, S))
            if not S and len({p[0] for p in pins}) < 2 and not lab and not n.startswith("unconnected-") and pins[0] not in self.skipped:
                self.err.append(f"pin hangs: {pins} {n}")
        for n, L in seen.items():
            if len(L) > 1 and not n.startswith("unconnected-"):
                for pins, lab, S in L:
                    if not lab and pins and pins[0] not in self.skipped:
                        self.err.append(f"{n}: a piece without a name {pins[:5]}")
        cross = [(a, b, n) for n, L in seen.items() for _, _, S in L for a, b, *_ in S if a[1] == b[1]]
        # the picture: every net one group with its wires, leads, dots and arrows
        for n, L in seen.items():
            if n.startswith("unconnected-"):
                continue
            thin, fat, dots, ends = [], [], [], collections.Counter()
            for pins, lab, S in L:
                for a, b, m, _ in S:
                    (fat if m else thin).append(self.hop(a, b, n, cross)); ends[key(a)] += 1; ends[key(b)] += 1
                by = {}
                for P, m in self.wires:
                    pass
            leads = {(key(a), key(e)) for ref, p, a, e in self.lead if self.net(ref, p) == n and a != e}
            for a, e in leads:
                hot = any(m and key(q) == a for *pq, m, _ in [s for L1 in L for s in L1[2]] for q in pq); (fat if hot else thin).append(f"M{xy(a)}L{xy(e)}"); ends[a] += 1
            corners = collections.Counter()
            for P, m in self.wires:
                for a, b, c in zip(P, P[1:], P[2:]):
                    corners[key(b)] += 1
            for k in list(ends):
                inner = sum(1 for pins, lab, S in L for a, b, *_ in S if key(a) != k != key(b) and min(a[0], b[0]) - .01 <= k[0] <= max(a[0], b[0]) + .01 and min(a[1], b[1]) - .01 <= k[1] <= max(a[1], b[1]) + .01)
                if ends[k] + 2 * inner >= 3:
                    dots.append(f'<circle class="dot" cx="{num(k[0])}" cy="{num(k[1])}" r="{4.2 if fat else 3.4}"/>')
            d1, d2 = "".join(sorted(thin)), "".join(sorted(fat)); arr = "".join(d for p, d in getattr(self, "arrows", []) if any(self.on(p, a, b) for _, _, S in L for a, b, *_ in S))
            self.nets[n] = sorted({p[0] for pins, *_ in L for p in pins})
            out.append((n == "GND", f'<g class="net t-{self.tone(n)}" data-n="{escape(n)}">' + (f'<path class="hit" d="{d1}{d2}"/>' if d1 or d2 else "") + (f'<path class="thin" d="{d1}"/>' if d1 else "") + (f'<path class="fat" d="{d2}"/>' if d2 else "") + "".join(dots) + (f'<path class="arr" d="{arr}"/>' if arr else "") + "</g>"))
        self.collide(segs + loose); self.refs = sorted({p[0] for p in self.parts})
        if self.err:
            raise SystemExit(f"{self.key}:\n  " + "\n  ".join(self.err))
        parts = "".join(f'<g class="part {escape(k)}" data-r="{r}"><rect class="hit" x="{num(b[0] - .4)}" y="{num(b[1] - .4)}" width="{num(b[2] - b[0] + .8)}" height="{num(b[3] - b[1] + .8)}"/>{body}{t}</g>' for r, b, body, t, k in self.parts)
        return f'<svg class="sch" viewBox="0 0 {num(self.w)} {num(self.h)}" role="img">' + "".join(self.under) + "".join(t for _, t in sorted(out, key=lambda q: not q[0])) + parts + "".join(getattr(self, "inner", [])) + "".join(self.over) + "</svg>"

    @staticmethod
    def hop(a, b, n, cross, r=.75):
        """a wire going up or down that crosses a wire of another net jumps over it in a small arc"""
        if a[0] != b[0]:
            return f"M{xy(a)}L{xy(b)}"
        x = a[0]; lo, hi = sorted((a[1], b[1])); Y = sorted({p[1] for p, q, m in cross if m != n and min(p[0], q[0]) + .05 < x < max(p[0], q[0]) - .05 and lo + .05 < p[1] < hi - .05})
        return f"M{xy((x, lo))}" + "".join(f"L{xy((x, y - r))}A{num(r)} {num(r)} 0 0 1 {xy((x, y + r))}" for y in Y) + f"L{xy((x, hi))}"

    @staticmethod
    def on(p, a, b):
        return min(a[0], b[0]) - .01 <= p[0] <= max(a[0], b[0]) + .01 and min(a[1], b[1]) - .01 <= p[1] <= max(a[1], b[1]) + .01

    def collide(self, segs):
        """words over words, over lines, over symbols, or outside the sheet"""
        hit = lambda a, b, e=0: a[0] < b[2] - e and a[2] > b[0] + e and a[1] < b[3] - e and a[3] > b[1] + e; self.warn = []
        lines = [[min(a[0], b[0]) - .12, min(a[1], b[1]) - .12, max(a[0], b[0]) + .12, max(a[1], b[1]) + .12] for a, b, *_ in segs] + [[min(a[0], e[0]) - .1, min(a[1], e[1]) - .1, max(a[0], e[0]) + .1, max(a[1], e[1]) + .1] for _, _, a, e in self.lead if a != e]
        for i, (b, s) in enumerate(self.texts):
            if not s.strip():
                continue
            if b[0] < 0 or b[1] < 0 or b[2] > self.w or b[3] > self.h:
                self.warn.append(f"«{s}» leaves the sheet {[round(v, 1) for v in b]}")
            for c, t in self.texts[i + 1:]:
                if t.strip() and hit(b, c, .05):
                    self.warn.append(f"«{s}» over «{t}»")
            if any(hit(b, q, .02) for q in lines):
                self.warn.append(f"«{s}» on a wire {[round(v, 1) for v in b]}")
            for c, r in self.solid:
                if hit(b, c, .1) and not (c[0] <= b[0] + .3 and c[1] <= b[1] + .3 and c[2] >= b[2] - .3 and c[3] >= b[3] - .3):
                    self.warn.append(f"«{s}» touches {r}")
        for i, (b, r) in enumerate(self.solid):
            for c, q in self.solid[i + 1:]:
                if hit(b, c, .1) and "волна" not in (r, q):
                    self.warn.append(f"{r} over {q}")
            for q in [[min(a[0], e[0]), min(a[1], e[1]), max(a[0], e[0]), max(a[1], e[1])] for a, e, *_ in segs]:
                if hit([q[0] - .01, q[1] - .01, q[2] + .01, q[3] + .01], b, .35) and not any(f == r and q[0] - .05 < e[0] < q[2] + .05 and q[1] - .05 < e[1] < q[3] + .05 and max(q[2] - q[0], q[3] - q[1]) < 3 for f, _, e, _ in self.lead):
                    r.startswith("точка") or self.warn.append(f"a wire goes through {r}: {[round(v, 1) for v in q]}")
