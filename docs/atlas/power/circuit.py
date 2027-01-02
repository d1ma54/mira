"""«Цепь»: the real sheets of KiCad, whole, one drawing per sheet; every part and every wire knows its name, so the mouse lights it up like on the other pictures.
Shapes come from KiCad's own plot, the nets from ../afe/sheets.py, which compares every joined wire with the netlist. Nothing is cut out or moved."""
import math
import re
import sys
import tempfile
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent; sys.path.append(str(HERE.parent / "afe"))
import sheets                                                                     # noqa: E402

BIG, SMALL = 2.1, 1.62                                                            # letters of Inter, mm: as wide as KiCad's own, but a little higher
NAMES = {"slot": "Слот и вход", "digital": "+5 и +3,3 В", "analog": "+18 и −18 В", "supervisor": "Контроллер, STOP"}
n2 = lambda v: f"{v:.2f}".rstrip("0").rstrip(".").replace("-0.", "-.").removeprefix("0") or "0"


def path(kind, q):
    if kind == 0:
        return "M" + "L".join(f"{n2(q[i])} {n2(q[i + 1])}" for i in range(0, len(q), 2))
    return f"M{n2(q[0])} {n2(q[1])}A{n2(q[2])} {n2(q[3])} {n2(q[4])} {int(q[5])} {int(q[6])} {n2(q[7])} {n2(q[8])}"


def shape(q):
    ink, w, full, kind, v = q; c = f'class="{"kb" if full == 1 else "kf" if full else "kl"}"' + (f' style="stroke-width:{n2(w)}"' if w > .2 else "")
    if kind == 1:
        return f'<rect {c} x="{n2(v[0])}" y="{n2(v[1])}" width="{n2(v[2])}" height="{n2(v[3])}"/>'
    if kind == 2:
        return f'<circle {c} cx="{n2(v[0])}" cy="{n2(v[1])}" r="{n2(v[2])}"/>'
    return f'<path {c} d="{path(kind, v)}"/>'


def ends(q):
    """corners of a shape"""
    v = q[4]
    return [(v[0], v[1]), (v[0] + v[2], v[1] + v[3])] if q[3] == 1 else [(v[0] - v[2], v[1] - v[2]), (v[0] + v[2], v[1] + v[2])] if q[3] == 2 else [(v[0], v[1]), (v[7], v[8])] if q[3] == 3 else list(zip(v[::2], v[1::2]))


def words(t, cls, size=None, at=None):
    """a text of the sheet; ~{NAME} is a name with a line over it: active when low"""
    _, x, y, a, turn, s, w = t; x, y = at or (x, y); over = re.fullmatch(r"~\{(.*)\}", w); z = size or (BIG if s > 1.5 else SMALL)
    return f'<text class="{cls}{" ov" if over else ""}" x="{n2(x)}" y="{n2(y)}"{("", " text-anchor=\"middle\"", " text-anchor=\"end\"")[a]}{f" transform=\"rotate({turn:g} {n2(x)} {n2(y)})\"" if turn else ""}{f" font-size=\"{z:g}\"" if z != BIG else ""}>{escape(over[1] if over else w)}</text>'


def draw(card, xml_pins, tone):
    """-> {file stem: (svg group, size, {ref: [boxes of its units]}, {net: [place, …]}, [flags: net, point, box])}; stops when a wire disagrees with the netlist"""
    nl = {}
    for (r, p), n in xml_pins.items():
        nl.setdefault(r, {})[p] = n
    root = Path(card) / "MIRA_Power.kicad_sch"; files, pgs = sheets.pages(root); got, _, bad, lost = sheets.solve(files, pgs, nl); assert not bad and not lost, (bad[:5], lost[:5]); out = {}
    with tempfile.TemporaryDirectory() as tmp:
        svgs = {k: f.read_text() for k, f in sheets.export(root, tmp).items()}
    for i, pg in enumerate(pgs):
        if not pg["names"]:
            continue
        f, stem = files[pg["file"]], Path(pg["file"]).stem; shapes, texts = sheets.plot(svgs[f"{root.stem}-{pg['names'][-1]}"]); net = lambda p: got[i].get(f.cluster("w", p), "")
        syms = [dict(ref=s["refs"][pg["path"]][0], unit=s["refs"][pg["path"]][1], box=s["box"], power=s["power"], value=s["value"], pins=s["pins"][s["refs"][pg["path"]][1]], shp=[], txt=[], many=len({o["refs"][pg["path"]][1] for o in f.symbols if o["refs"][pg["path"]][0] == s["refs"][pg["path"]][0]}) > 1, at=s["at"]) for s in f.symbols]
        # where KiCad keeps the number and the value of every part
        for s, raw in zip(syms, sheets.find(f.tree, "symbol")):
            s["prop"] = {p[1]: (p[2], sheets.fl(sheets.find(p, "at")[0][1:3])) for p in sheets.find(raw, "property")}; s["dnp"] = sheets.one(raw, "dnp") == "yes"
        inside = lambda s, P, m: all(s["box"][0] - m <= x <= s["box"][2] + m and s["box"][1] - m <= y <= s["box"][3] + m for x, y in P); area = lambda s: (s["box"][2] - s["box"][0]) * (s["box"][3] - s["box"][1])
        flags, free, notes = [], [], []
        for q in shapes:
            if q[0] == 4:
                flags.append(q); continue
            if q[0] in (5, 6, 7):
                continue
            own = [s for s in syms if inside(s, ends(q), .35)] or [s for s in syms if inside(s, ends(q), 2.6)]
            (min(own, key=area)["shp"] if own else free).append(q)
        taken = []
        for t in texts:
            ink, x, y, a, turn, z, w = t
            if ink == 7:
                notes.append(t); continue
            if ink == 4:
                taken.append(t); continue
            if z > 1.5 and ink != 2 or w in NAMES:
                best = [(abs(p[1][0] - x) + 4 * abs(p[1][1] - y), j) for j, s in enumerate(syms) for k in ("Reference", "Value") for p in [s["prop"].get(k)] if p and w in ((s["ref"], s["ref"] + chr(64 + s["unit"])) if k == "Reference" else (p[0], p[0] + " DNP"))]
                assert best, ("a text without an owner", w, pg["names"]); syms[min(best)[1]]["txt"].append(t); continue
            own = [s for s in syms if inside(s, [(x, y)], 1.9)]
            assert own, ("a pin text without an owner", w, x, y, pg["names"]); min(own, key=area)["txt"].append(t)
        assert not free, ("shapes without an owner", free[:3], pg["names"])
        nets, boxes, seen, flag = {}, {}, {}, []
        group = lambda n: nets.setdefault(n, dict(d=[], dot=[], more=[], say=[]))
        for w in f.wires:
            g = group(net(w[0])); g["d"].append("M" + "L".join(f"{n2(x)} {n2(y)}" for x, y in w)); seen.setdefault(net(w[0]), []).append(w[0])
        for p in f.dots:
            group(net(p))["dot"].append(f'<circle cx="{n2(p[0])}" cy="{n2(p[1])}" r=".55"/>')
        for kind, name, p, turn in f.labels:
            g = group(net(p)); own = [q for q in flags if any(math.dist(p, e) < 2.6 for e in ends(q))]; g["more"] += [f'<path class="kflag" d="{path(0, q[4])}"/>' for q in own]; t = min((t for t in taken if t[6] == name), key=lambda t: abs(t[1] - p[0]) + abs(t[2] - p[1])); g["say"].append(words(t, "kn")); k = len(name) * .6 * BIG + 2.6; flag.append([net(p), p[0], p[1], *({0: (p[0], p[1] - 1.5, p[0] + k, p[1] + 1.5), 180: (p[0] - k, p[1] - 1.5, p[0], p[1] + 1.5), 90: (p[0] - 1.5, p[1] - k, p[0] + 1.5, p[1]), 270: (p[0] - 1.5, p[1], p[0] + 1.5, p[1] + k)}[int(turn) % 360])]); seen.setdefault(net(p), []).append(p)
        parts = []
        for s in syms:
            n = net(s["pins"][0]["at"]) if s["power"] else None; body = "".join(map(shape, s["shp"]))
            if s["power"]:
                if s["value"] != "PWR_FLAG":                                       # the flag is a note for KiCad's own check, not a part
                    group(n)["more"].append(body); group(n)["say"] += [words(t, "kn") for t in s["txt"] if t[6] != "GND"]
                continue
            b = list(s["box"])
            for t in s["txt"]:                                                     # the place of a part holds its number and its value too
                if t[5] > 1.5 and t[0] != 2:
                    k = len(t[6]) * .58 * BIG / 2; b = [min(b[0], t[1] - k), min(b[1], t[2] - 1.8), max(b[2], t[1] + k), max(b[3], t[2] + .4)]
            supply = len(s["pins"]) < 4 and all(p["kind"] in ("power_in", "power_out") for p in s["pins"]); boxes.setdefault(s["ref"], []).append([round(v, 1) for v in b] + [int(supply), chr(64 + s["unit"])])
            k = lambda t: "kp" if t[0] == 2 else "ki" if t[5] < 1.5 else "kr" if t[6].startswith(s["ref"]) else "kv"
            q = s["box"]; parts.append((area(s), f'<g class="part{" dnp" if s["dnp"] else ""}" data-r="{s["ref"]}">{body}{"".join(words(t, k(t)) for t in s["txt"])}<rect class="hit" x="{n2(q[0] - .6)}" y="{n2(q[1] - .6)}" width="{n2(q[2] - q[0] + 1.2)}" height="{n2(q[3] - q[1] + 1.2)}"/></g>'))
        html = "".join(f'<rect class="kz" x="{n2(z[0])}" y="{n2(z[1])}" width="{n2(z[2] - z[0])}" height="{n2(z[3] - z[1])}"/>' for z in f.zones) + "".join(words(t, "kt" if t[5] > 1.8 else "kc", size={1.69: 2, 1.33: 1.6}.get(t[5], t[5] * 1.1)) for t in notes)
        for n, g in nets.items():
            d = "".join(g["d"]); c = f'class="net t-{tone(n)}" data-n="{escape(n)}"' if n and not n.startswith("unconnected-") else 'class="net t-sig"'
            html += f'<g {c}>{f"""<path class="thin" d="{d}"/><path class="hit" d="{d}"/>""" if d else ""}{"".join(g["dot"])}{"".join(g["more"])}{"".join(g["say"])}</g>'
        cross = [sheets.fl(sheets.find(q, "at")[0][1:3]) for q in sheets.find(f.tree, "no_connect")]; html += '<path class="knc" d="' + "".join(f"M{n2(x - .7)} {n2(y - .7)}L{n2(x + .7)} {n2(y + .7)}M{n2(x - .7)} {n2(y + .7)}L{n2(x + .7)} {n2(y - .7)}" for x, y in cross) + '"/>'
        html += "".join(h for _, h in sorted(parts, key=lambda q: -q[0]))
        out[stem] = (html, [max(z[2] for z in f.zones) + 4, max(z[3] for z in f.zones) + 4], boxes, seen, flag)
    return out
