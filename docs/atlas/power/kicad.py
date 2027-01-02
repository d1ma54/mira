"""What the drawings of the atlas take from KiCad: the symbols exactly as the schematic has them, the values, and who is connected to whom.
Everything is counted in steps of the KiCad grid, 1.27 mm, and y grows downwards."""
import collections
import math
import re
import sys
from pathlib import Path
from xml.etree import ElementTree

sys.path.append(str(Path(__file__).resolve().parents[1] / "afe"))
from sheets import fl, find, one, parse                                       # noqa: E402

G = 1.27


def turn(p, rot, mir):
    """rot counter-clockwise by quarters, then the mirror left to right"""
    x, y = p
    for _ in range(rot // 90 % 4):
        x, y = y, -x
    return (-x if mir else x, y)


def arc(a, m, b):
    """three points of an arc -> radius, large, sweep of an svg arc from a to b"""
    (x1, y1), (x2, y2), (x3, y3) = a, m, b; d = 2 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    if abs(d) < 1e-9:
        return None
    ux = ((x1 ** 2 + y1 ** 2) * (y2 - y3) + (x2 ** 2 + y2 ** 2) * (y3 - y1) + (x3 ** 2 + y3 ** 2) * (y1 - y2)) / d
    uy = ((x1 ** 2 + y1 ** 2) * (x3 - x2) + (x2 ** 2 + y2 ** 2) * (x1 - x3) + (x3 ** 2 + y3 ** 2) * (x2 - x1)) / d
    r = math.hypot(x1 - ux, y1 - uy); t = [math.atan2(p[1] - uy, p[0] - ux) for p in (a, m, b)]; sweep = (x2 - x1) * (y3 - y1) - (y2 - y1) * (x3 - x1) > 0
    full = (t[2] - t[0]) % (2 * math.pi) if sweep else (t[0] - t[2]) % (2 * math.pi)
    return r, int(full > math.pi), int(sweep)


class Lib:
    """sym[id][unit] = (shapes, pins); part[ref] = (id, value). A shape: (kind, points or numbers, width 1-3, fill '', 'o' or 'b')"""

    def __init__(self, folder):
        self.sym, self.part, self.units = {}, {}, collections.defaultdict(set)
        for f in sorted(Path(folder).glob("*.kicad_sch")):
            t = parse(f.read_text())
            for s in find(find(t, "lib_symbols")[0], "symbol") if find(t, "lib_symbols") else []:
                self.sym.setdefault(s[1], self.read(s))
            for s in find(t, "symbol"):
                p = {q[1]: q[2] for q in find(s, "property")}; r = p["Reference"]
                if r[0] != "#":
                    self.part[r] = (one(s, "lib_name") or one(s, "lib_id"), p["Value"]); self.units[r].add(int(one(s, "unit", 1, "1")))

    @staticmethod
    def read(s):
        raw, pt = collections.defaultdict(lambda: ([], [])), lambda g, k: (round(float(find(g, k)[0][1]) / G, 4), round(-float(find(g, k)[0][2]) / G, 4))
        for u in find(s, "symbol"):
            n = int(re.fullmatch(r".*_(\d+)_(\d+)", u[1])[1])
            for g in u[2:]:
                if not isinstance(g, list):
                    continue
                w = float(one(find(g, "stroke")[0], "width")) if find(g, "stroke") else 0; w = 3 if w > .4 else 2 if w > .2 else 1; fill = {"outline": "o", "background": "b"}.get(one(find(g, "fill")[0], "type") if find(g, "fill") else "", "")
                if g[0] == "rectangle":
                    raw[n][0].append(("rect", [pt(g, "start"), pt(g, "end")], w, fill))
                elif g[0] == "polyline":
                    raw[n][0].append(("line", [(round(float(q[1]) / G, 4), round(-float(q[2]) / G, 4)) for q in find(find(g, "pts")[0], "xy")], w, fill))
                elif g[0] == "circle":
                    raw[n][0].append(("circle", [pt(g, "center")], w, fill, float(one(g, "radius")) / G))
                elif g[0] == "arc":
                    raw[n][0].append(("arc", [pt(g, k) for k in ("start", "mid", "end")], w, fill))
                elif g[0] == "pin":
                    a = fl(find(g, "at")[0][1:4]); d = math.radians(a[2]); L = float(one(g, "length", 1, "0")) / G; x, y = a[0] / G, -a[1] / G
                    raw[n][1].append(dict(num=one(g, "number"), name=one(g, "name"), at=(round(x, 4), round(y, 4)), end=(round(x + L * math.cos(d), 4), round(y - L * math.sin(d), 4)), hide=bool(find(g, "hide")), kind=g[1]))
        return {n: (raw[0][0] + raw[n][0], raw[0][1] + raw[n][1]) for n in {*raw} - {0} or {1}}


def netlist(xml):
    """{(part, pin): net}, {net: [(part, pin)]}"""
    pin, net = {}, {}
    for n in ElementTree.parse(xml).getroot().iter("net"):
        k = n.get("name"); net[k] = [(x.get("ref"), x.get("pin")) for x in n.iter("node")]
        for q in net[k]:
            pin[q] = k
    return pin, net
