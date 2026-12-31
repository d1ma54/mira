"""Schematic sheets of the card for the net viewer: shapes and texts exactly as KiCad plots them, plus our own tracing that tells which net every wire belongs to.

The look comes from `kicad-cli sch export svg`. The nets come from the .kicad_sch files: wires, junctions, labels, sheet pins and power symbols are joined
the way KiCad joins them, and every joined piece is compared with the netlist. One pin that disagrees stops the build.
"""
import collections
import math
import json
import re
import subprocess
from pathlib import Path
from xml.etree import ElementTree

TOK = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+')


def parse(s):
    st = [[]]
    for m in TOK.finditer(s):
        t = m.group(0)
        if t == "(":
            st.append([])
        elif t == ")":
            x = st.pop(); st[-1].append(x)
        else:
            st[-1].append(t[1:-1].replace('\\"', '"').replace("\\n", "\n").replace("\\\\", "\\") if t[0] == '"' else t)
    return st[0][0]


def find(node, head):
    return [c for c in node if isinstance(c, list) and c and c[0] == head]


def one(node, head, i=1, default=None):
    f = find(node, head)
    return f[0][i] if f else default


def fl(xs):
    return [float(x) for x in xs]


def key(x, y):
    return round(x, 2), round(y, 2)


class Union:
    def __init__(self):
        self.up = {}

    def root(self, a):
        self.up.setdefault(a, a)
        while self.up[a] != a:
            self.up[a] = self.up[self.up[a]]; a = self.up[a]
        return a

    def join(self, a, b):
        self.up[self.root(a)] = self.root(b)


def place(at, rot, mir, x, y):
    """library point (y up) to the sheet (y down)"""
    a = math.radians(-rot); c, s = math.cos(a), math.sin(a); y = -y; u, v = x * c - y * s, x * s + y * c                    # KiCad turns the symbol first, then mirrors it
    return round(at[0] + (-u if mir == "y" else u), 3), round(at[1] + (-v if mir == "x" else v), 3)


def expand(name):
    """members of a bus name: DAC_A[0..13] -> DAC_A0 ... DAC_A13"""
    m = re.fullmatch(r"(.*)\[(\d+)\.\.(\d+)\](.*)", name)
    if not m:
        return []
    a, b = int(m[2]), int(m[3])
    return [f"{m[1]}{i}{m[4]}" for i in range(min(a, b), max(a, b) + 1)]


class File:
    """one .kicad_sch file: joined pieces (clusters) of wires with their pins, labels and sheet pins"""

    def __init__(self, path):
        self.path = Path(path); t = self.tree = parse(self.path.read_text())
        seg = lambda kind: [tuple(key(*fl(p[1:3])) for p in find(find(w, "pts")[0], "xy")) for w in find(t, kind)]
        self.wires, self.buses = seg("wire"), seg("bus")
        self.dots = [key(*fl(find(j, "at")[0][1:3])) for j in find(t, "junction")]
        self.entries = [(key(*(p := fl(find(e, "at")[0][1:3]))), key(p[0] + float(find(e, "size")[0][1]), p[1] + float(find(e, "size")[0][2]))) for e in find(t, "bus_entry")]
        self.labels = [(k, l[1], key(*fl(find(l, "at")[0][1:3])), float((find(l, "at")[0] + ["0"])[3])) for k in ("label", "global_label", "hierarchical_label") for l in find(t, k)]
        self.sheets = [dict(name=next(p[2] for p in find(s, "property") if p[1] == "Sheetname"), file=next(p[2] for p in find(s, "property") if p[1] == "Sheetfile"), uuid=one(s, "uuid"),
                            box=fl(find(s, "at")[0][1:3]) + fl(find(s, "size")[0][1:3]), pins=[(p[1], key(*fl(find(p, "at")[0][1:3]))) for p in find(s, "pin")]) for s in find(t, "sheet")]
        libs = {s[1]: s for s in find(find(t, "lib_symbols")[0], "symbol")} if find(t, "lib_symbols") else {}
        self.symbols = []
        for s in find(t, "symbol"):
            L = libs[one(s, "lib_name") or one(s, "lib_id")]; at = find(s, "at")[0]; pos = fl(at[1:3]); rot = float(at[3]) if len(at) > 3 else 0.; mir = one(s, "mirror")
            refs = {q[1]: (one(q, "reference"), int(one(q, "unit", 1, "1"))) for i in find(s, "instances") for pr in find(i, "project") for q in find(pr, "path")}      # every page has its own number and its own unit
            pins, box = {}, []
            for unit in {u for _, u in refs.values()}:
                pins[unit] = []
                for u in find(L, "symbol"):
                    m = re.fullmatch(r"(.*)_(\d+)_(\d+)", u[1])
                    if int(m[2]) not in (0, unit) or int(m[3]) > 1:
                        continue
                    for p in find(u, "pin"):
                        a = fl(find(p, "at")[0][1:4]); n = float(one(p, "length", 1, "0")); q = place(pos, rot, mir, a[0], a[1]); e = place(pos, rot, mir, a[0] + n * math.cos(math.radians(a[2])), a[1] + n * math.sin(math.radians(a[2])))
                        pins[unit].append(dict(num=one(p, "number"), name=one(p, "name"), kind=p[1], at=key(*q), end=e)); box += [q, e]
                    for g in u:
                        if isinstance(g, list) and g[0] == "rectangle":
                            box += [place(pos, rot, mir, *fl(find(g, k)[0][1:3])) for k in ("start", "end")]
                        elif isinstance(g, list) and g[0] == "polyline":
                            box += [place(pos, rot, mir, *fl(p[1:3])) for p in find(find(g, "pts")[0], "xy")]
                        elif isinstance(g, list) and g[0] == "circle":
                            c, r = fl(find(g, "center")[0][1:3]), float(one(g, "radius")); box += [place(pos, rot, mir, c[0] - r, c[1] - r), place(pos, rot, mir, c[0] + r, c[1] + r)]
                        elif isinstance(g, list) and g[0] == "arc":
                            box += [place(pos, rot, mir, *fl(find(g, k)[0][1:3])) for k in ("start", "mid", "end")]
            self.symbols.append(dict(refs=refs, value={p[1]: p[2] for p in find(s, "property")}.get("Value", ""), power=bool(find(L, "power")), pins=pins,
                                     box=[min(p[0] for p in box), min(p[1] for p in box), max(p[0] for p in box), max(p[1] for p in box)] if box else [*pos, *pos], at=pos))
        self.zones = []                                                                                            # the framed sections of the sheet: rectangle and title
        for r in find(t, "rectangle"):
            a, b = fl(find(r, "start")[0][1:3]), fl(find(r, "end")[0][1:3]); q = [min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])]
            name = min(((p[1] - q[1], w[1]) for w in find(t, "text") for p in [fl(find(w, "at")[0][1:3])] if q[0] <= p[0] <= q[2] and q[1] <= p[1] <= q[3] and re.match(r"\d+\s", w[1])), default=(99, ""))
            if name[0] < 6:
                self.zones.append([*q, name[1]])
        self.join()

    def join(self):
        u = Union(); on = lambda p, a, b: abs((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) < .02 and min(a[0], b[0]) - .01 <= p[0] <= max(a[0], b[0]) + .01 and min(a[1], b[1]) - .01 <= p[1] <= max(a[1], b[1]) + .01
        for kind, lines in (("w", self.wires), ("b", self.buses)):
            segs = [(a, b) for w in lines for a, b in zip(w, w[1:])]
            for a, b in segs:
                u.join((kind, a), (kind, b))
            for p in self.dots + [l[2] for l in self.labels] + [q for s in self.sheets for _, q in s["pins"]]:       # a junction or a label joins the wire it lies on
                for a, b in segs:
                    if on(p, a, b):
                        u.join((kind, p), (kind, a))
            if kind == "b":                                                                                        # buses also join end to middle
                for a, b in segs:
                    for p in (a, b):
                        for c, d in segs:
                            if on(p, c, d):
                                u.join((kind, p), (kind, c))
        for a, b in self.entries:                                                                                  # the wire end of an entry carries the wire
            for p in (a, b):
                if any(on(p, c, d) for w in self.wires for c, d in zip(w, w[1:])) or any(l[2] == p for l in self.labels):
                    u.root(("w", p))
        names = {}
        for s in self.symbols:
            for p in sum(s["pins"].values(), []):
                u.root(("w", p["at"]))
                if s["power"] and p["kind"] == "power_in":
                    k = ("power", s["value"]); names.setdefault(k, p["at"]); u.join(("w", p["at"]), ("w", names[k]))
        for kind, name, p, _ in self.labels:
            if not expand(name):
                k = ("label", name); names.setdefault(k, p); u.join(("w", p), ("w", names[k]))
        for s in self.sheets:
            for name, p in s["pins"]:
                u.root(("b" if expand(name) else "w", p))
        self.u = u; roots = sorted({u.root(k) for k in list(u.up)}, key=str); self.index = {r: i for i, r in enumerate(roots)}; self.count = len(roots)

    def cluster(self, kind, p):
        return self.index[self.u.root((kind, p))]


def pages(root):
    """every page of the project: (path of uuids, names, file)"""
    root = Path(root); files = {}; out = []

    def walk(name, path, names):
        f = files.setdefault(name, None) or File(root.parent / name); files[name] = f; out.append(dict(path=path, names=names, file=name)); i = len(out) - 1; out[i]["kids"] = {}
        for s in f.sheets:
            out[i]["kids"][s["uuid"]] = len(out); walk(s["file"], path + "/" + s["uuid"], names + [s["name"]])
    top = File(root); files[root.name] = top; walk(root.name, "/" + one(top.tree, "uuid"), [])
    return files, out


def solve(files, pgs, nl):
    """net name of every cluster on every page; buses get the list of their members' nets"""
    got = [dict() for _ in pgs]; bad = []

    def put(i, c, n, why):
        if got[i].setdefault(c, n) != n:
            bad.append((pgs[i]["names"], why, got[i][c], n))
    pin = {(r, p): n for r, d in nl.items() for p, n in d.items()}; seen = set()
    for i, pg in enumerate(pgs):
        f = files[pg["file"]]
        for s in f.symbols:
            ref, unit = s["refs"][pg["path"]]
            for p in s["pins"][unit]:
                c = f.cluster("w", p["at"])
                if s["power"]:
                    if p["kind"] == "power_in":
                        put(i, c, s["value"], "power symbol")
                    continue
                n = pin.get((ref, p["num"]))
                if n is None:
                    bad.append((pg["names"], ref, p["num"], "pin is not in the netlist")); continue
                seen.add((ref, p["num"]))
                if not n.startswith("unconnected-"):                                                                # stacked reserve pins: KiCad gives each its own name
                    put(i, c, n, f"{ref}.{p['num']}")
    lab = [{name: files[pg["file"]].cluster("w", p) for kind, name, p, _ in files[pg["file"]].labels if not expand(name)} for pg in pgs]
    while True:                                                                                                    # names travel through the sheet pins until nothing changes
        before = sum(map(len, got))
        for i, pg in enumerate(pgs):
            f = files[pg["file"]]
            for s in f.sheets:
                k = pg["kids"][s["uuid"]]
                for name, p in s["pins"]:
                    if expand(name):
                        continue
                    a, b = f.cluster("w", p), lab[k].get(name)
                    if b is None:
                        bad.append((pg["names"], name, "sheet pin without a label", "")); continue
                    if a in got[i]:
                        put(k, b, got[i][a], "sheet pin " + name)
                    if b in got[k]:
                        put(i, a, got[k][b], "sheet pin " + name)
        if sum(map(len, got)) == before:
            break
    member = {}

    def bus(i, name):
        """nets of the members of a bus called `name` on page i"""
        if (i, name) in member:
            return member[i, name]
        member[i, name] = out = set(); f = files[pgs[i]["file"]]
        for m in expand(name):
            if lab[i].get(m) in got[i]:
                out.add(got[i][lab[i][m]])
        for c in {f.cluster("b", p) for kind, n, p, _ in f.labels if n == name}:
            for s in f.sheets:
                for n, p in s["pins"]:
                    if expand(n) and f.cluster("b", p) == c:
                        out |= bus(pgs[i]["kids"][s["uuid"]], n)
            for kind, n, p, _ in f.labels:
                if expand(n) and n != name and f.cluster("b", p) == c:
                    out |= bus(i, n)
        return out
    wide = []
    for i, pg in enumerate(pgs):
        f = files[pg["file"]]; w = collections.defaultdict(set)
        for kind, n, p, _ in f.labels:
            if expand(n):
                w[f.cluster("b", p)] |= bus(i, n)
        for s in f.sheets:
            for n, p in s["pins"]:
                if expand(n):
                    w[f.cluster("b", p)] |= bus(pg["kids"][s["uuid"]], n)
        wide.append(w)
    lost = [k for k in pin if k not in seen]
    return got, wide, bad, lost


NUM = r"(-?[\d.]+)"
SHAPE = re.compile(r'<g class="stroked-text">.*?</g>|<g transform="rotate\(' + NUM + r'[^)]*\)">|<g style="([^"]*)">|<g [^>]*>|</g>|<(path|rect|circle|text)\b([^>]*)>(?:([^<]*)</text>)?', re.S)
INK = {"840000": 0, "006464": 1, "A90000": 2, "0F0F0F": 3, "725600": 4, "009600": 5, "DC2828": 5, "787878": 5, "000084": 6, "0000C2": 7,
       "9B9B98": 0, "DC090D": 0, "939390": 1}                                # a part that is not mounted: grey and crossed out


def plot(svg):
    """shapes [ink, width, fill, kind, numbers] and texts [ink, x, y, anchor, turn, size, string] of a page plotted by KiCad; wires and buses are left out, they come from File"""
    shapes, texts, stack = [], [], [("", 0.)]
    at = lambda s, k: float(re.search(rf'\b{k}="([^"]*)"', s)[1])
    for m in SHAPE.finditer(svg):
        s = m.group(0)
        if s.startswith("</g"):
            stack.pop(); continue
        if s.startswith("<g"):
            if "stroked-text" not in s[:30]:
                stack.append((m[2] if m[2] is not None else stack[-1][0], float(m[1]) if m[1] else stack[-1][1]))
            continue
        kind, a, st = m[3], m[4], stack[-1][0]; own = re.search(r'style="([^"]*)"', a); st = own[1] if own else st
        col = (re.search(r"stroke:#(\w{6})", st) or re.search(r"fill:\s*#(\w{6})", st) or [0, ""])[1]; w = float((re.search(r"stroke-width:([\d.]+)", st) or [0, "0"])[1]); fill = re.search(r"fill:\s*#(\w{6})", st)
        if col not in INK:
            continue
        ink = INK[col]; full = 0 if not fill else 1 if fill[1] == "FFFFC2" else 2
        if kind == "text":
            texts.append([ink, round(at(a, "x"), 2), round(at(a, "y"), 2), {"start": 0, "middle": 1, "end": 2}[re.search(r'text-anchor="(\w+)"', a)[1]], stack[-1][1], round(at(a, "font-size"), 2), ElementTree.fromstring(f"<t>{m[5]}</t>").text or ""])
        elif ink in (5, 6) and kind != "circle":
            continue
        elif kind == "rect":
            shapes.append([ink, w, full, 1, [round(at(a, k), 2) for k in ("x", "y", "width", "height")]])
        elif kind == "circle":
            shapes.append([ink, w, full, 2, [round(at(a, k), 2) for k in ("cx", "cy", "r")]])
        else:
            d = re.search(r'\bd="([^"]*)"', a)[1]
            if re.search(r"[AaCcQq]", d):
                n = fl(re.findall(r"-?[\d.]+", d)); n = n[:9] if len(n) == 11 and re.search(r"A.*L.*Z", d) else n; shapes.append([ink, w, full, 3, [round(v, 2) for v in n]]); continue
            p = [round(v, 2) for v in fl(re.findall(r"-?[\d.]+", d))]
            if len(p) >= 4 and (len(set(zip(p[::2], p[1::2]))) > 1):
                shapes.append([ink, w, full, 0, p + (p[:2] if re.search(r"[Zz]", d) else [])])
    once = lambda q: [json.loads(k) for k in dict.fromkeys(json.dumps(x) for x in q)]                                      # KiCad draws every symbol twice, first the body, then the lines over it
    return once(shapes), once(texts)


def export(root, tmp):
    subprocess.run(["kicad-cli", "sch", "export", "svg", "-e", "-n", "-o", str(tmp), str(root)], check=True, capture_output=True)
    return {f.stem: f for f in Path(tmp).glob("*.svg")}
