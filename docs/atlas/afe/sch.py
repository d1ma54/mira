"""Small schematic drawing library for the AFE page.

Figures are drawn on a grid of 10 px. Every pin of a drawn part is a point; wires join points. After a figure is
drawn, check() compares its connections with the netlist exported from KiCad: pins that are joined in the figure must
be on one net, and one net drawn in several pieces must carry a label on each piece. A wrong wire stops the build.
"""
import re
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path

U = 10
POWER = {"GND", "+15V", "-15V", "+3.3VA", "+3V3", "+5V", "+2V5", "+2V8", "+1V1", "+1V8"}
SHOW = {"-15V": "−15 В", "+15V": "+15 В", "+3.3VA": "+3,3 В ан.", "+3V3": "+3,3 В", "+5V": "+5 В", "+2V5": "+2,5 В",
        "+2V8": "+2,8 В", "+1V1": "+1,1 В", "+1V8": "+1,8 В"}


class Netlist:
    def __init__(self, xml):
        root = ET.parse(xml).getroot()
        self.comp, self.net = {}, {}
        for c in root.find("components"):
            props = {p.get("name"): p.get("value") for p in c.findall("property")}
            self.comp[c.get("ref")] = dict(value=c.findtext("value") or "", fp=(c.findtext("footprint") or "").split(":")[-1],
                                           sheet=c.find("sheetpath").get("names"), lcsc=props.get("LCSC", ""), dnp="dnp" in props)
        for n in root.find("nets"):
            for x in n.findall("node"):
                self.net[(x.get("ref"), x.get("pin"))] = n.get("name")
        self.pins = {}
        for (ref, pin), net in self.net.items():
            self.pins.setdefault(ref, {})[pin] = net


def extent(parts):
    """Bounding box of the drawn SVG elements (text width is estimated); the only path commands used are M L H V h v l a z."""
    xs, ys = [], []
    for s in parts:
        tag = re.match(r"<(\w+)", s)[1]
        at = lambda k: float(re.search(rf' {k}="([^"]+)"', s)[1])
        if tag == "text":
            x, y = at("x"), at("y"); body = re.sub(r"&\w+;", "x", re.search(r">([^<]*)<", s)[1]); w = len(body) * (8.3 if 'class="r"' in s or 'class="p"' in s else 7.8)
            x0 = x - w / 2 if "middle" in s else x - w if 'anchor="end"' in s else x
            xs += [x0, x0 + w]; ys += [y - 11, y + 4]
        elif tag == "rect":
            xs += [at("x"), at("x") + at("width")]; ys += [at("y"), at("y") + at("height")]
        elif tag == "circle":
            xs += [at("cx") - at("r"), at("cx") + at("r")]; ys += [at("cy") - at("r"), at("cy") + at("r")]
        elif tag == "path":
            x = y = 0
            for c, arg in re.findall(r"([MLHVhvlaz])([^MLHVhvlaz]*)", re.search(r' d="([^"]+)"', s)[1]):
                n = [float(v) for v in re.findall(r"-?[0-9.]+", arg)]
                step = {"M": 2, "L": 2, "l": 2, "a": 7}.get(c, 1)
                for i in range(0, len(n), step):
                    q = n[i:i + step]
                    if c in "ML": x, y = q
                    elif c == "l": x, y = x + q[0], y + q[1]
                    elif c == "a": x, y = x + q[5], y + q[6]
                    elif c == "H": x = q[0]
                    elif c == "V": y = q[0]
                    elif c == "h": x += q[0]
                    elif c == "v": y += q[0]
                    xs.append(x); ys.append(y)
    return min(xs) - 10, min(ys) - 8, max(xs) + 10, max(ys) + 8


def figure(name, parts, label, cap, defs="", over=()):
    """over: invisible areas that open the net viewer (data-see: net, data-part: part)"""
    x0, y0, x1, y1 = extent(parts)
    return (f'<figure id="fig-{name}"><div class="scroll"><svg viewBox="{x0:.0f} {y0:.0f} {x1 - x0:.0f} {y1 - y0:.0f}" style="--w:{x1 - x0:.0f}px" role="img" aria-label="{escape(label, quote=True)}">'
            + defs + "".join(parts) + "".join(over) + f"</svg></div><figcaption>{cap}</figcaption></figure>")


def on(p, a, b):
    """Point p lies on segment a-b (axis-parallel or not)."""
    (x, y), (x1, y1), (x2, y2) = p, a, b
    if not (min(x1, x2) - 1e-6 <= x <= max(x1, x2) + 1e-6 and min(y1, y2) - 1e-6 <= y <= max(y1, y2) + 1e-6):
        return False
    return abs((x2 - x1) * (y - y1) - (y2 - y1) * (x - x1)) < 1e-6


class Sheet:
    def __init__(self, name, w, h, nl, label):
        self.name, self.w, self.h, self.nl, self.label = name, w, h, nl, label
        self.out, self.pin, self.lab, self.seg, self.drawn, self.top = [], [], [], [], set(), 0
        self.body, self.over = [], []

    # ---- primitives -------------------------------------------------------------------------------------------------
    def add(self, s):
        self.out.append(s)

    def line(self, *pts, cls="s"):
        d = "M" + "L".join(f"{x * U:g} {y * U:g}" for x, y in pts)
        self.add(f'<path class="{cls}" d="{d}"/>')

    def text(self, x, y, s, cls="", a="start"):
        if s == "":
            return
        an = {"start": "", "middle": ' text-anchor="middle"', "end": ' text-anchor="end"'}[a]
        c = f' class="{cls}"' if cls else ""
        self.add(f'<text x="{x * U:g}" y="{y * U:g}"{an}{c}>{escape(str(s))}</text>')

    def rect(self, x, y, w, h, cls="s", r=0):
        self.add(f'<rect class="{cls}" x="{x * U:g}" y="{y * U:g}" width="{w * U:g}" height="{h * U:g}"' + (f' rx="{r}"' if r else "") + "/>")

    def circle(self, x, y, r, cls="s"):
        self.add(f'<circle class="{cls}" cx="{x * U:g}" cy="{y * U:g}" r="{r:g}"/>')

    def wire(self, *pts, hot=False, dash=False):
        for a, b in zip(pts, pts[1:]):
            self.seg.append((a, b))
        self.line(*pts, cls="w" + (" hot" if hot else "") + (" dash" if dash else ""))

    def P(self, ref, pin, x, y):
        if ref:
            self.pin.append(((x, y), ref, str(pin)))
            self.drawn.add(ref)

    def zone(self, ref, x0, y0, x1, y1, net=False):
        """area of a part (or of a power symbol, a label) that opens the viewer"""
        if ref and not ref.startswith("unconnected"):
            self.body.append(f'<rect class="hit z" data-{"see" if net else "part"}="{escape(ref)}" x="{x0 * U:g}" y="{y0 * U:g}" width="{(x1 - x0) * U:g}" height="{(y1 - y0) * U:g}"/>')

    def beside(self, ref, x, y, h, w, side, *words):
        """zone of an upright part with its two lines of text on one side"""
        t = 1.4 + .82 * max(len(str(s)) for s in words)
        self.zone(ref, x - t if side == "l" else x - w, y - h, x + w if side == "l" else x + t, y + h)

    def val(self, ref, val):
        return val if val is not None else rus(self.nl.comp[ref]["value"]) if ref else ""

    # ---- parts ------------------------------------------------------------------------------------------------------
    def R(self, ref, x, y, d="h", pins="12", val=None, hot=False, side=None, name=None):
        h = " hot" if hot else ""
        if d == "h":
            self.rect(x - 1.7, y - .65, 3.4, 1.3, "b" + h)
            self.line((x - 3, y), (x - 1.7, y), cls="w" + h); self.line((x + 1.7, y), (x + 3, y), cls="w" + h)
            self.P(ref, pins[0], x - 3, y); self.P(ref, pins[1], x + 3, y)
            self.text(x, y - 1.15, name or ref, "r", "middle"); self.text(x, y + 2.05, self.val(ref, val), "v", "middle"); self.zone(ref, x - 1.9, y - 2.3, x + 1.9, y + 2.2)
        else:
            self.rect(x - .65, y - 1.7, 1.3, 3.4, "b" + h)
            self.line((x, y - 3), (x, y - 1.7), cls="w" + h); self.line((x, y + 1.7), (x, y + 3), cls="w" + h)
            self.P(ref, pins[0], x, y - 3); self.P(ref, pins[1], x, y + 3)
            tx, a = (x - 1.2, "end") if side == "l" else (x + 1.2, "start")
            self.text(tx, y - .15, name or ref, "r", a); self.text(tx, y + 1.35, self.val(ref, val), "v", a); self.beside(ref, x, y, 1.8, .9, side, name or ref, self.val(ref, val))

    def C(self, ref, x, y, d="v", pins="12", val=None, side=None, pol=False, name=None):
        if d == "v":
            self.line((x - 1.2, y - .3), (x + 1.2, y - .3), cls="k"); self.line((x - 1.2, y + .3), (x + 1.2, y + .3), cls="k")
            self.line((x, y - 2), (x, y - .3), cls="w"); self.line((x, y + .3), (x, y + 2), cls="w")
            self.P(ref, pins[0], x, y - 2); self.P(ref, pins[1], x, y + 2)
            tx, a = (x - 1.6, "end") if side == "l" else (x + 1.6, "start")
            self.text(tx, y - .1, name or ref, "r", a); self.text(tx, y + 1.4, self.val(ref, val), "v", a); self.beside(ref, x, y, 1.7, 1.3, side, name or ref, self.val(ref, val))
            if pol:
                self.text(x + .5, y - .8, "+", "v")
        else:
            self.line((x - .3, y - 1.2), (x - .3, y + 1.2), cls="k"); self.line((x + .3, y - 1.2), (x + .3, y + 1.2), cls="k")
            self.line((x - 2, y), (x - .3, y), cls="w"); self.line((x + .3, y), (x + 2, y), cls="w")
            self.P(ref, pins[0], x - 2, y); self.P(ref, pins[1], x + 2, y)
            t = max(1.4, .4 * len(f"{name or ref}  {self.val(ref, val)}")); self.zone(ref, x - t, y - (1.3 if side == "b" else 2.8), x + t, y + (3.1 if side == "b" else 1.3))
            if side == "b":
                self.text(x, y + 2.7, f"{name or ref}  {self.val(ref, val)}", "v", "middle")
            else:
                self.text(x, y - 1.6, f"{name or ref}  {self.val(ref, val)}", "v", "middle")

    def L(self, ref, x, y, val=None):
        d = f"M{(x - 3) * U:g} {y * U:g}h12" + "a4.5 4.5 0 0 1 9 0" * 4 + "h12"
        self.add(f'<path class="w" d="{d}"/>')
        self.P(ref, 1, x - 3, y); self.P(ref, 2, x + 3, y)
        self.text(x, y - 1.15, ref, "r", "middle"); self.text(x, y + 1.7, self.val(ref, val), "v", "middle"); self.zone(ref, x - 1.9, y - 2.3, x + 1.9, y + 2)

    def FB(self, ref, x, y, pins="12", val="120 Ом на 100 МГц"):
        self.rect(x - 1.7, y - .55, 3.4, 1.1, "fill")
        self.line((x - 3, y), (x + 3, y), cls="w")
        self.P(ref, pins[0], x - 3, y); self.P(ref, pins[1], x + 3, y)
        self.text(x, y - 1.15, ref, "r", "middle"); self.zone(ref, x - 1.9, y - 2.3, x + 1.9, y + (2.2 if val else .8))
        if val:
            self.text(x, y + 1.95, val, "v", "middle")

    def D(self, ref, x, y, up=True, k="1", a="2", val=None, side=None, led=False):
        """Vertical diode; up=True: cathode at the top."""
        s = 1 if up else -1
        self.add(f'<path class="fill" d="M{(x - 1) * U:g} {(y + .8 * s) * U:g}h20L{x * U:g} {(y - .8 * s) * U:g}z"/>')
        self.line((x - 1.1, y - .8 * s), (x + 1.1, y - .8 * s), cls="k")
        self.line((x, y - 2.2), (x, y + 2.2), cls="w")
        self.P(ref, k, x, y - 2.2 * s); self.P(ref, a, x, y + 2.2 * s)
        tx, an = (x - 1.6, "end") if side == "l" else (x + 1.6, "start")
        self.text(tx, y - .1, ref, "r", an); self.text(tx, y + 1.4, self.val(ref, val), "v", an); self.beside(ref, x, y, 1.7, 1.3, side, ref, self.val(ref, val))

    def opamp(self, ref, x, y, plus, minus, out, top="+", name=None, val=None, vp=None, vn=None, hot=""):
        """Triangle: inputs at (x, y-1.5) and (x, y+1.5), output at (x+7, y). top: which input is above."""
        self.add(f'<path class="b" d="M{(x + 1) * U:g} {(y - 3) * U:g}v60l50 -30z"/>')
        yp, ym = (y - 1.5, y + 1.5) if top == "+" else (y + 1.5, y - 1.5)
        for q, seg in zip("+-o", (((x, yp), (x + 1, yp)), ((x, ym), (x + 1, ym)), ((x + 6, y), (x + 7, y)))):
            self.line(*seg, cls="w hot" if q in hot else "w")
        self.text(x + 1.4, yp + .45, "+", "pm"); self.text(x + 1.4, ym + .45, "−", "pm")
        self.P(ref, plus, x, yp); self.P(ref, minus, x, ym); self.P(ref, out, x + 7, y)
        self.text(x + 4.4, y - 2.6, name or ref, "r")
        self.text(x + 4.4, y + 3.4, self.val(ref, val), "v"); self.zone(ref, x + 1, y - 2.4, x + 6, y + 2.4)
        if vp:
            self.line((x + 2.5, y - 2.1), (x + 2.5, y - 3.3), cls="w"); self.P(ref, vp, x + 2.5, y - 3.3); self.rail(x + 2.5, y - 3.3, self.nl.net[(ref, vp)])
        if vn:
            self.line((x + 2.5, y + 2.1), (x + 2.5, y + 3.3), cls="w"); self.P(ref, vn, x + 2.5, y + 3.3)
            net = self.nl.net[(ref, vn)]
            self.gnd(x + 2.5, y + 3.3) if net == "GND" else self.rail(x + 2.5, y + 3.3, net, down=True)

    def sw(self, ref, x, y, p1, p2, closed=False, d="h", name="", ctl="", sel=None, hot=False, tx=None):
        """Switch section between p1 (left/top) and p2 (right/bottom). sel: control pin, its net is checked by the label ctl."""
        h = " hot" if hot else ""
        if d == "h":
            self.line((x - 3, y), (x - 1.3, y), cls="w" + h); self.line((x + 1.3, y), (x + 3, y), cls="w" + h)
            self.line((x - 1.3, y), (x + 1.3, y) if closed else (x + 1.1, y - 1.25), cls="k" + h)
            self.circle(x - 1.3, y, 2.6, "dotc"); self.circle(x + 1.3, y, 2.6, "dotc")
            self.P(ref, p1, x - 3, y); self.P(ref, p2, x + 3, y)
            self.text(x, y - 1.9, name, "r", "middle"); self.text(x, y + 1.9, ctl, "v", "middle"); self.zone(ref, x - 1.8, y - 3, x + 1.8, y + 2.1)
        else:
            self.line((x, y - 3), (x, y - 1.3), cls="w" + h); self.line((x, y + 1.3), (x, y + 3), cls="w" + h)
            self.line((x, y + 1.3), (x, y - 1.3) if closed else (x - 1.25, y - 1.1), cls="k" + h)
            self.circle(x, y - 1.3, 2.6, "dotc"); self.circle(x, y + 1.3, 2.6, "dotc")
            self.P(ref, p1, x, y - 3); self.P(ref, p2, x, y + 3)
            self.text(x + 1.2, y - .15, name, "r"); self.text(x + 1.2, y + 1.35, ctl, "v"); self.beside(ref, x, y, 1.7, 1.4, "", name, ctl)

    def box(self, ref, x, y, w, h, title, sub="", pins=(), ty=None):
        """IC body. pins: (side, offset, number, name[, label]) — side l/r/t/b, offset from the corner; the pin end is 2 units outside."""
        self.rect(x, y, w, h, "b"); self.zone(ref, x, y, x + w, y + h)
        ty = ty if ty is not None else h / 2
        self.text(x + w / 2, y + ty, title, "r", "middle")
        for i, s in enumerate(sub.split("|") if sub else []):
            self.text(x + w / 2, y + ty + 1.5 * (i + 1), s, "v", "middle")
        for side, o, num, nm, *more in pins:
            ends = {"l": ((x - 2, y + o), (x, y + o)), "r": ((x + w + 2, y + o), (x + w, y + o)), "t": ((x + o, y - 2), (x + o, y)), "b": ((x + o, y + h + 2), (x + o, y + h))}[side]
            self.line(*ends, cls="w")
            (ex, ey), _ = ends
            for one in str(num).split(","):
                self.P(ref, one, ex, ey)
            show = more[0] if more else str(num).replace(",", ", ")
            if side == "l":
                self.text(x + .5, y + o + .45, nm); self.text(x - .4, y + o - .35, show, "n", "end")
            elif side == "r":
                self.text(x + w - .5, y + o + .45, nm, "", "end"); self.text(x + w + .4, y + o - .35, show, "n")
            elif side == "t":
                self.text(x + o, y + 1.5, nm, "", "middle"); self.text(x + o + .4, y - .5, show, "n")
            else:
                self.text(x + o, y + h - .6, nm, "", "middle"); self.text(x + o + .4, y + h + 1.4, show, "n")

    def gnd(self, x, y):
        self.line((x, y), (x, y + .8), cls="w")
        for i, w in enumerate((1.1, .7, .3)):
            self.line((x - w, y + .8 + i * .45), (x + w, y + .8 + i * .45), cls="k")
        self.lab.append(((x, y), "GND")); self.zone("GND", x - 1.4, y, x + 1.4, y + 2.2, True)

    def rail(self, x, y, net, down=False, name=None):
        s = 1 if down else -1
        self.line((x, y), (x, y + .9 * s), cls="w"); self.line((x - 1, y + .9 * s), (x + 1, y + .9 * s), cls="k")
        self.text(x, y + (2.3 if down else -1.4), name or SHOW.get(net, net), "p", "middle"); self.zone(net, x - 2.6, y - (0 if down else 2.6), x + 2.6, y + (2.6 if down else 0), True)
        self.lab.append(((x, y), net))

    def port(self, x, y, name, net, d="r", sub="", hot=False):
        """Signal label at a wire end. d: r - the text is to the right, l - to the left."""
        self.circle(x, y, 3.2, "port" + (" hot" if hot else ""))
        a, tx = ("start", x + .8) if d == "r" else ("end", x - .8)
        self.text(tx, y + .45, name, "r", a)
        if sub:
            for i, s in enumerate(sub.split("|")):
                self.text(tx, y + 1.95 + 1.5 * i, s, "v", a)
        self.lab.append(((x, y), net)); w = .8 + .83 * len(name); self.zone(net, x if d == "r" else x - w, y - 1, x + w if d == "r" else x, y + 1, True)

    # ---- result -----------------------------------------------------------------------------------------------------
    def check(self):
        pts = [p for p, *_ in self.pin] + [p for p, _ in self.lab] + [p for s in self.seg for p in s]
        par = list(range(len(pts)))

        def find(i):
            while par[i] != i:
                par[i] = par[par[i]]; i = par[i]
            return i
        idx = {}
        for i, p in enumerate(pts):
            k = (round(p[0], 3), round(p[1], 3))
            if k in idx:
                par[find(i)] = find(idx[k])
            else:
                idx[k] = i
        for a, b in self.seg:
            ia = idx[(round(a[0], 3), round(a[1], 3))]
            for k, i in idx.items():
                if on(k, a, b):
                    par[find(i)] = find(ia)
        groups = {}
        for i, (p, ref, pin) in enumerate(self.pin):
            groups.setdefault(find(i), dict(pins=[], labs=[]))["pins"].append((ref, pin))
        for j, (p, net) in enumerate(self.lab):
            groups.setdefault(find(len(self.pin) + j), dict(pins=[], labs=[]))["labs"].append(net)
        err, seen = [], {}
        for g in groups.values():
            nets = {self.nl.net.get(p, f"?{p}") for p in g["pins"]} | set(g["labs"])
            if len(nets) > 1:
                err.append(f"joined in the figure, different nets: {sorted(nets)} pins {g['pins']}")
            for n in nets:
                seen.setdefault(n, []).append(g)
        for n, gs in seen.items():
            if len(gs) > 1 and not all(g["labs"] for g in gs) and not n.startswith("unconnected"):
                err.append(f"net {n} is drawn in {len(gs)} pieces without labels: {[g['pins'] for g in gs if not g['labs']]}")
        if err:
            raise SystemExit(f"{self.name}: " + "\n  ".join(err))
        # areas that open the viewer: parts, then every wire with its net
        by = {}
        for a, b in self.seg:
            by.setdefault(find(idx[(round(a[0], 3), round(a[1], 3))]), []).append((a, b))
        self.over = list(self.body)
        for g, segs in by.items():
            net = next(iter({self.nl.net.get(p) for p in groups.get(g, dict(pins=[]))["pins"]} | set(groups.get(g, dict(labs=[]))["labs"])), "")
            if net and not net.startswith("unconnected"):
                self.over.append(f'<path class="hit" data-see="{escape(net)}" d="' + "".join(f"M{a[0] * U:g} {a[1] * U:g}L{b[0] * U:g} {b[1] * U:g}" for a, b in segs) + '"/>')
        # junction dots
        dots, ends = [], {}
        for a, b in self.seg:
            for p in (a, b):
                ends[(round(p[0], 3), round(p[1], 3))] = ends.get((round(p[0], 3), round(p[1], 3)), 0) + 1
        for k in {(round(p[0], 3), round(p[1], 3), ref) for p, ref, _ in self.pin}:
            ends[k[:2]] = ends.get(k[:2], 0) + 1
        for k, n in ends.items():
            inner = sum(1 for a, b in self.seg if on(k, a, b) and k not in ((round(a[0], 3), round(a[1], 3)), (round(b[0], 3), round(b[1], 3))))
            if n + 2 * inner >= 3:
                dots.append(k)
        for x, y in dots:
            self.circle(x, y, 2.8, "j")
        return len(self.pin)

    def svg(self, cap):
        n = self.check()
        print(f"{self.name}: {n} pins match the netlist")
        return figure(self.name, self.out, self.label, cap, over=self.over)


UNIT = {"p": "пФ", "n": "нФ", "u": "мкФ"}


def rus(v):
    """'24.9k 0.1%' -> '24,9 кОм 0,1 %', '2.2p C0G' -> '2,2 пФ C0G'."""
    p = v.split(" ")
    m = re.fullmatch(r"([0-9.]+)([pnu]|uH|k|M|R|)", p[0])
    if not m:
        return v.replace("tant.", "тантал")
    num = m[1].replace(".", ",")
    unit = {"uH": "мкГн", "k": "кОм", "M": "МОм", "R": "Ом", "": "Ом"}.get(m[2]) or UNIT[m[2]]
    rest = " ".join(p[1:]).replace("tant.", "тантал").replace("50V", "50 В").replace("25V", "25 В").replace(".", ",").replace("%", " %")
    return f"{num} {unit}" + (f" {rest}" if rest else "")
