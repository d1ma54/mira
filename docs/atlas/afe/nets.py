"""Data of the net viewer: sheets of the schematic, copper of the board and who is connected to whom. 

build.py calls pack(). Needs KiCad: kicad-cli draws the sheets, pcbnew reads the board in a separate process (nets.py --copper BOARD OUT).
"""
import base64
import collections
import concurrent.futures
import json
import math
import re
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
AFE = HERE.parents[2] / "hardware/AFE"
NAMES = {"Net-(FB101-Pad1)": "+18 В из слота", "Net-(D101-K)": "+18 В после фильтра", "Net-(FB102-Pad1)": "−18 В из слота", "Net-(D102-A)": "−18 В после фильтра", "Net-(FB103-Pad1)": "+5 В из слота", "+5V": "+5 В после фильтра",
         "Net-(FB104-Pad1)": "+3,3 В из слота", "+3V3": "+3,3 В после фильтра", "Net-(D105-K)": "+15 В до резистора", "+15V": "+15 В", "Net-(U107-VOUT)": "−15 В до резистора", "-15V": "−15 В", "GND": "Земля", "+1V1": "1,1 В, ядро ПЛИС", "+1V8": "1,8 В, АЦП осциллографа", "+2V5": "2,5 В, быстрые пары ПЛИС",
         "+2V8": "2,8 В, усилители осциллографа", "+3.3VA": "3,3 В для ЦАП", "Net-(C210-Pad1)": "2,5 В, ФАПЧ ПЛИС", "/Precise ADCs/AVCC_A": "5 В, точный АЦП A", "/Precise ADCs/AVCC_B": "5 В, точный АЦП B",
         "Net-(D410-K2)": "1,8 В, осциллограф A, вход", "Net-(C468-Pad1)": "1,8 В, осциллограф A, данные", "Net-(D510-K2)": "1,8 В, осциллограф B, вход", "Net-(C568-Pad1)": "1,8 В, осциллограф B, данные"}
TITLE = {"MIRA_AFE.kicad_sch": "Вся карта", "fpga.kicad_sch": "ПЛИС и регистры", "power.kicad_sch": "Слот и питание", "channels.kicad_sch": "Каналы", "precise_adc.kicad_sch": "Точные АЦП"}


def netlist(xml):
    pins, nets = collections.defaultdict(dict), {}
    for n in ElementTree.parse(xml).getroot().iter("net"):
        nets[n.get("name")] = [(x.get("ref"), x.get("pin"), x.get("pinfunction") or "") for x in n.iter("node")]
        for r, p, _ in nets[n.get("name")]:
            pins[r][p] = n.get("name")
    return pins, nets


def copper(path):
    """board as numbers in 0.01 mm: outline, parts, pads, tracks joined into chains, vias, teardrops, filled areas (ground planes are only named)"""
    import pcbnew
    b = pcbnew.LoadBoard(str(path)); e = b.GetBoardEdgesBoundingBox(); cu = list(b.GetEnabledLayers().CuStack()); at = {l: i for i, l in enumerate(cu)}
    X = lambda v: round((v - e.GetX()) / 1e4); Y = lambda v: round((v - e.GetY()) / 1e4); S = lambda v: round(v / 1e4)

    def chords(t):
        if t.GetClass() != "PCB_ARC":
            return [(X(t.GetStart().x), Y(t.GetStart().y)), (X(t.GetEnd().x), Y(t.GetEnd().y))]
        c, r = t.GetCenter(), t.GetRadius(); a = math.atan2(t.GetStart().y - c.y, t.GetStart().x - c.x); sw = math.radians(t.GetAngle().AsDegrees())
        n = max(1, math.ceil(abs(sw) / (2 * math.acos(max(-1, 1 - 1e4 / max(r, 2e4))))))                                    # a chord leaves the arc by 0.01 mm at most
        return [(X(t.GetStart().x), Y(t.GetStart().y)), *[(X(c.x + r * math.cos(a + sw * i / n)), Y(c.y + r * math.sin(a + sw * i / n))) for i in range(1, n)], (X(t.GetEnd().x), Y(t.GetEnd().y))]
    runs, vias, length = collections.defaultdict(list), collections.defaultdict(list), collections.defaultdict(lambda: collections.defaultdict(float))
    for t in b.GetTracks():
        n = t.GetNetname()
        if t.GetClass() == "PCB_VIA":
            on = [at[l] for l in cu if t.IsOnLayer(l)]; vias[n].append([X(t.GetPosition().x), Y(t.GetPosition().y), S(t.GetWidth(cu[on[0]])), on[0], on[-1]])
        else:
            runs[n, at[t.GetLayer()], S(t.GetWidth())].append(chords(t)); length[n][at[t.GetLayer()]] += t.GetLength() / 1e6
    tracks = collections.defaultdict(list)
    for (n, l, w), segs in runs.items():                                                                                       # join segments that share an end into chains
        ends = collections.defaultdict(list)
        for i, s in enumerate(segs):
            ends[s[0]].append(i); ends[s[-1]].append(i)
        left = set(range(len(segs)))
        while left:
            i = next((k for k in left if any(len(ends[p]) != 2 for p in (segs[k][0], segs[k][-1]))), None); i = min(left) if i is None else i; left.discard(i); c = list(segs[i])
            if len(ends[c[0]]) == 2 and len(ends[c[-1]]) != 2:
                c.reverse()
            while len(ends[c[-1]]) == 2:
                j = next((k for k in ends[c[-1]] if k in left), None)
                if j is None:
                    break
                left.discard(j); c += segs[j][1:] if segs[j][0] == c[-1] else segs[j][-2::-1]
            tracks[n].append([l, w, [v for p in c for v in p]])
    parts, pads = [], collections.defaultdict(list)
    for f in b.GetFootprints():
        r = f.GetReference(); back = f.IsFlipped(); fab = [g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer() == (pcbnew.B_Fab if back else pcbnew.F_Fab) and g.GetClass() == "PCB_SHAPE"]
        q = [p.GetBoundingBox() for p in f.Pads()]; box = fab or q
        if not box or r.startswith(("H", "#", "REF", "KO", "G")) and not f.Pads():
            continue
        parts.append([r, int(back), X(min(k.GetLeft() for k in box)), Y(min(k.GetTop() for k in box)), X(max(k.GetRight() for k in box)), Y(max(k.GetBottom() for k in box))])
        for p in f.Pads():
            l = [i for i in (0, len(cu) - 1) if p.IsOnLayer(cu[i])]
            if not l:
                continue
            z = p.GetSize(cu[l[0]]); round_ = p.GetShape(cu[l[0]]) in (pcbnew.PAD_SHAPE_CIRCLE, pcbnew.PAD_SHAPE_OVAL); g = p.GetBoundingBox() if p.GetShape(cu[l[0]]) == pcbnew.PAD_SHAPE_CUSTOM else None; a = round(p.GetOrientation().AsDegrees()) % 180
            w, h = (g.GetWidth(), g.GetHeight()) if g else (z.y, z.x) if a == 90 else (z.x, z.y); c = g.GetCenter() if g else p.GetPosition()
            pads[p.GetNetname()].append([len(parts) - 1, p.GetNumber(), X(c.x), Y(c.y), S(w), S(h), 0 if a in (0, 90) or g else a, int(round_), l[0] if len(l) == 1 else -1])
    areas, drops, planes = collections.defaultdict(list), collections.defaultdict(list), collections.defaultdict(set); whole = e.GetWidth() / 1e6 * e.GetHeight() / 1e6
    for z in b.Zones():
        if z.GetIsRuleArea():
            continue
        for l in cu:
            if z.IsOnLayer(l) and z.HasFilledPolysForLayer(l):
                ps = pcbnew.SHAPE_POLY_SET(z.GetFilledPolysList(l)); size = ps.Area() / 1e12
                if z.GetNetname() == "GND":
                    if size > .5 * whole:
                        planes["GND"].add(at[l])
                    continue
                ps.Simplify() if hasattr(ps, "Simplify") else None
                for i in range(ps.OutlineCount()):
                    ring = []
                    for c in [ps.Outline(i), *[ps.Hole(i, h) for h in range(ps.HoleCount(i))]]:
                        pt = []
                        for k in range(c.PointCount()):
                            q = (X(c.CPoint(k).x), Y(c.CPoint(k).y))
                            if not pt or abs(q[0] - pt[-1][0]) + abs(q[1] - pt[-1][1]) > 6:
                                pt.append(q)
                        if len(pt) > 2:
                            ring.append([v for q in pt for v in q])
                    if ring:
                        (drops if z.IsTeardropArea() else areas)[z.GetNetname()].append([at[l], *ring])
    edge = []
    ps = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(ps, True)
    for i in range(ps.OutlineCount()):
        edge.append([v for k in range(ps.Outline(i).PointCount()) for v in (X(ps.Outline(i).CPoint(k).x), Y(ps.Outline(i).CPoint(k).y))])
    return dict(w=S(e.GetWidth()), h=S(e.GetHeight()), layers=[b.GetLayerName(l) for l in cu], edge=edge, parts=parts, pads=dict(pads), tracks=dict(tracks), vias=dict(vias), areas=dict(areas), drops=dict(drops), planes={k: sorted(v) for k, v in planes.items()},
                length={n: {k: round(v, 1) for k, v in d.items()} for n, d in length.items()})


def number(ref, shift):
    m = re.fullmatch(r"([A-Z]+)(\d+)([A-Z]?)", ref)
    return f"{m[1]}{int(m[2]) + shift}{m[3]}" if m else ref


def book(root, nl, tmp, src, recv):
    """sheets for the viewer: one drawing per file, and per page the nets of its wires and the shift of its part numbers"""
    import flow
    import sheets
    files, pgs = sheets.pages(root); got, wide, bad, lost = sheets.solve(files, pgs, nl)
    assert not bad and not lost, (bad[:5], lost[:5])
    svg = sheets.export(root, tmp); top = Path(root).stem; index = {}; nets = sorted({n for d in nl.values() for n in d.values() if not n.startswith("unconnected-")}); index = {n: i for i, n in enumerate(nets)}
    draw, out, texts0, sides0 = {}, [], {}, {}; own_refs = [{s["refs"][p["path"]][0] for s in files[p["file"]].symbols} for p in pgs]

    def below(i):
        """parts of a page and of all pages under it"""
        return own_refs[i].union(*(below(k) for k in pgs[i]["kids"].values()))

    def sides(i):
        """points of the pins on page i that feed and take every joined piece of wires"""
        f = files[pgs[i]["file"]]; S, T = collections.defaultdict(list), collections.defaultdict(list)
        for s in f.symbols:
            ref, unit = s["refs"][pgs[i]["path"]]
            for p in s["pins"][unit] if not s["power"] else []:
                n = got[i].get(f.cluster("w", p["at"]), ""); q = (ref, p["num"])
                if q in src.get(n, []):
                    S[f.cluster("w", p["at"])].append((src[n].index(q), p["at"]))
                elif q in recv.get(n, []) and not flow.still(n, q, src[n]):
                    T[f.cluster("w", p["at"])].append((recv[n].index(q), p["at"]))
        return tuple({c: [p for _, p in sorted(v)] for c, v in d.items()} for d in (S, T))

    def inner(i):
        f = files[pgs[i]["file"]]; at = {p: (pgs[i]["kids"][s["uuid"]], name) for s in f.sheets for name, p in s["pins"]}; under = {k: below(k) for k in pgs[i]["kids"].values()}
        def look(kind, c, p):
            k, _ = at[p]; ns = wide[i].get(c, ()) if kind == "b" else [got[i].get(c, "")]
            return "s" if any(a in under[k] for n in ns for a, _ in src.get(n, [])) else "t" if any(a in under[k] for n in ns for a, _ in recv.get(n, [])) else ""
        return look
    for i, pg in enumerate(pgs):
        f = files[pg["file"]]; shapes, texts = sheets.plot(svg["-".join([top, *pg["names"]])].read_text()); refs = [s["refs"][pg["path"]][0] for s in f.symbols]
        if pg["file"] not in draw:
            texts0[pg["file"]] = (texts, refs); size = re.search(r'viewBox="0\.0+ 0\.0+ ([\d.]+) ([\d.]+)"', svg["-".join([top, *pg["names"]])].read_text())
            owner = [None] * len(shapes); inside = lambda b, x, y, d: b[0] - d <= x <= b[2] + d and b[1] - d <= y <= b[3] + d; area = lambda b: (b[2] - b[0] + 1) * (b[3] - b[1] + 1); order = sorted(range(len(f.symbols)), key=lambda k: area(f.symbols[k]["box"])); own = [[] for _ in f.symbols]
            units = [s["refs"][pg["path"]][1] for s in f.symbols]; spot = lambda x, y: (round(x, 1), round(y, 1)); ends = [{spot(*v) for p in s["pins"][units[k]] for v in (p["at"], p["end"])} for k, s in enumerate(f.symbols)]

            def holder(x, y, pts):                                                                                   # the symbol a drawn shape belongs to: it ends at a pin of it, then the smallest box, then the nearest middle
                mid = lambda b: math.hypot((b[0] + b[2]) / 2 - x, (b[1] + b[3]) / 2 - y)
                return min((k for k in order if inside(f.symbols[k]["box"], x, y, .1)), key=lambda k: (not ends[k] & pts, round(area(f.symbols[k]["box"])), mid(f.symbols[k]["box"])), default=None)
            for j, (ink, w, full, kind, n) in enumerate(shapes):
                if ink == 7:
                    continue
                x, y = (n[0] + n[2] / 2, n[1] + n[3] / 2) if kind == 1 else (n[0], n[1]) if kind == 2 else ((n[0] + n[-2]) / 2, (n[1] + n[-1]) / 2) if kind == 3 else (sum(n[::2]) / len(n[::2]), sum(n[1::2]) / len(n[1::2]))
                owner[j] = holder(x, y, {spot(*n[i:i + 2]) for i in range(0, len(n), 2)} if kind == 0 else set())
            used = set()
            for k, s in enumerate(f.symbols):                                                                        # the number and the value stand next to the symbol
                unit = s["refs"][pg["path"]][1]; c = [(s["box"][0] + s["box"][2]) / 2, (s["box"][1] + s["box"][3]) / 2]
                for want in ((refs[k], refs[k] + chr(64 + unit)), (s["value"],)):
                    q = min(((math.hypot(t[1] - c[0], t[2] - c[1]), j) for j, t in enumerate(texts) if t[6] in want and j not in used and t[0] == 1), default=(99, 0))
                    if q[0] < 40:
                        used.add(q[1]); own[k].append(q[1])
            for j, t in enumerate(texts):
                if j not in used and t[0] in (0, 1, 2):
                    k = next((k for k in order if not f.symbols[k]["power"] and inside(f.symbols[k]["box"], t[1], t[2], .6 if t[0] == 2 else .1)), None)
                    if k is not None:
                        own[k].append(j)
            ranks = sorted(range(len(shapes)), key=lambda j: (-1 if owner[j] is None else owner[j], j)); span = {}
            for new, j in enumerate(ranks):
                span.setdefault(owner[j], [new, new])[1] = new + 1
            sides0[pg["file"]] = sides(i); look = inner(i); wires, buses, island = flow.sheet(f, *sides0[pg["file"]], look); tag = []       # tag: a written name of a net [cluster, text, island, what is behind a sheet pin]
            for name, p, port in [(l[1], l[2], 0) for l in f.labels] + [(n, p, 1) for s in f.sheets for n, p in s["pins"]]:
                q = min(((math.hypot(t[1] - p[0], t[2] - p[1]), j) for j, t in enumerate(texts) if t[6] == name), default=(99, 0)); kind = "b" if sheets.expand(name) else "w"
                if q[0] < 12:
                    tag.append([f.cluster(kind, p), q[1], island(kind, p), look(kind, f.cluster(kind, p), p) if port else ""])
            tag += [[f.cluster("w", s["pins"][units[k]][0]["at"]), own[k][0], island("w", s["pins"][units[k]][0]["at"]), ""] for k, s in enumerate(f.symbols) if s["power"] and s["value"] != "PWR_FLAG" and own[k]]
            known = {q for q in refs if not q.startswith("#")}
            bare = [refs[k] for k, s in enumerate(f.symbols) if not s["power"] and (k not in span or not own[k])]; assert not bare, f"{pg['file']}: symbols without a drawing or a number {bare}"
            clean = tidy(f.symbols, own, [list(t) for t in texts])
            draw[pg["file"]] = dict(zones=f.zones or [[0, 0, 9999, 9999, "1  " + pg["names"][-1] if pg["names"] else "1  Card"]], w=float(size[1]), h=float(size[2]), shapes=[[*shapes[j][:4], *shapes[j][4]] for j in ranks], texts=clean, wires=wires, buses=buses,
                                    reft=[j for j, t in enumerate(texts) if re.sub(r"(?<=\d)[A-Z]$", "", t[6]) in known], dots=[[f.cluster("w", p) if ("w", p) in f.u.up else -1, *p] for p in f.dots], tags=tag, boxes=[[round(v, 1) for v in s["box"]] + [s["name"], s["file"]] for s in f.sheets],
                                    syms=[[*[round(v, 1) for v in s["box"]], int(s["power"]), *span.get(k, [0, 0]), own[k], [[p["num"], f.cluster("w", p["at"]), *p["at"], *[round(v, 2) for v in p["end"]], island("w", p["at"])] for p in s["pins"][units[k]]]] for k, s in enumerate(f.symbols)])
        assert sides(i) == sides0[pg["file"]], (pg["names"], "the current does not run as on the first page of this file")
        first, refs1 = texts0[pg["file"]]; m = [(int(re.sub(r"\D", "", a)), int(re.sub(r"\D", "", b))) for a, b in zip(refs1, refs) if not a.startswith("#")]; shift = m[0][1] - m[0][0] if m else 0
        assert all(b - a == shift for a, b in m), "part numbers of the pages do not follow one shift"
        known = {r for r in refs1 if not r.startswith("#")}; plain = lambda t: re.sub(r"[A-Z]$", "", t)
        there = collections.defaultdict(list)
        for t in texts:
            there[t[6]].append(t[1:3])
        want = [(number(t[6], shift) if plain(t[6]) in known else t[6], t[1:3]) for t in first]                          # the same drawing except for the part numbers; a longer number moves its text a little
        assert len(first) == len(texts) and all(min((math.dist(p, q) for q in there[t]), default=9) < 2 for t, p in want), pg["names"]
        c = [index.get(got[i].get(k), -1) for k in range(f.count)]; name = pg["names"][-1] if pg["names"] else ""
        title = f"Канал {name[2:]}" if pg["file"] == "channel.kicad_sch" else ("Осциллограф A" if "ADC A" in name else "Осциллограф B") if pg["file"] == "scope_adc.kicad_sch" else TITLE[pg["file"]]
        out.append([title, pg["file"], shift, c, {k: sorted(index[n] for n in v) for k, v in wide[i].items()}, [refs1[k] if refs1[k][0] != "#" else "" for k in range(len(refs1))] if pg["file"] not in {o[1] for o in out} else 0])
    return dict(files=draw, pages=out), nets


def short(routes, index):
    """walks for the page: every step keeps its different copies once and a string that says which copy belongs to which channel"""
    def once(v):
        u = []; [u.append(x) for x in v if x not in u]; return u, "".join(f"{u.index(x):x}" for x in v)
    return {k: [[*once([[index[n] for n, _, _ in v] for v in s["v"]]), *once(s["x"]), s["t"], s["g"], *([s["y"]] if s.get("y") else [])] for s in w["steps"]] for k, w in routes.items()}


def tidy(symbols, own, texts):
    """the atlas only: names that KiCad writes over each other. The + and − of an amplifier are drawn once, a pin without a name (~) gets none,
    and the name of a supply that falls into the body of a chip goes to the other side of its arrow"""
    for k, s in enumerate(symbols):
        mine = [texts[j] for j in own[k]]
        if s["power"]:
            for t in mine[:1]:
                b = next((q["box"] for q in symbols if not q["power"] and len(q["pins"]) and q["box"][0] < t[1] < q["box"][2] and q["box"][1] < t[2] < q["box"][3] and q["box"][2] - q["box"][0] > 8), None)
                if b:
                    up = t[2] < (s["box"][1] + s["box"][3]) / 2; t[2] = round(s["box"][3] + t[5] * 1.1 if up else s["box"][1] - t[5] * .4, 2)
            continue
        drawn = {t[6].replace("−", "-") for t in mine if t[0] == 0}
        for t in mine:
            if t[0] == 0 and t[6] in ("+", "−"):
                t[1] = round(t[1] - .35, 2)                                      # clear of the turned name beside it
            if t[6] == "~" or t[0] != 0 and t[6] in ("+", "-") and t[6] in drawn:
                t[6] = ""
    return texts


def pack(xml, walk, value, root=AFE / "MIRA_AFE.kicad_sch", board=AFE / "MIRA_AFE.kicad_pcb"):
    """all data as text for the page (json, deflate, base64), the names of the nets and the drawn map. walk: what walks.build returned"""
    import flow, links, paths, rails, roads
    pins, nets = netlist(xml); routes, src, main = walk; supply = set(NAMES)
    recv = {n: flow.ends(n, src[n], main.get(n), pins, nets, value, supply) if src[n] else [] for n in src}
    with tempfile.TemporaryDirectory() as tmp, concurrent.futures.ThreadPoolExecutor(1) as pool:
        job = pool.submit(subprocess.run, ["/usr/bin/python3", __file__, "--copper", str(board), tmp + "/copper.json"], check=True, capture_output=True)
        bk, names = book(root, pins, tmp, src, recv); job.result(); c = json.loads(Path(tmp, "copper.json").read_text())
    assert set(NAMES) <= set(names), set(NAMES) - set(names)
    plain = lambda n: n.replace("{slash}", "/"); real = lambda n: plain(n) if n and not n.startswith("unconnected-") else ""
    pads = {}
    for n, q in c["pads"].items():
        pads.setdefault(real(n), []).extend(q)
    for n in names:                                                                                                  # the board must carry exactly the connections of the schematic
        want = {(a, b) for a, b, _ in nets[n]}; have = {(c["parts"][p[0]][0], p[1]) for p in pads.get(n, [])}
        assert want == have, (n, sorted(want ^ have)[:6])
        func = {(a, b): f for a, b, f in nets[n]}
        for p in pads[n]:
            f = func[c["parts"][p[0]][0], p[1]]; f = re.sub(r"_" + re.escape(p[1]) + "$", "", f)
            if f and f != p[1] and f not in ("~", "1", "2", "K", "A") or f in ("K", "A"):
                p.append(f)
    c["pads"] = pads
    for k in ("tracks", "vias", "areas", "drops", "length"):
        c[k] = {plain(n): v for n, v in c[k].items() if plain(n) in set(names)}
    c["tracks"] = {n: flow.copper(n, t, c["vias"].get(n, []), pads[n], c["areas"].get(n, []), c["parts"], len(c["layers"]) - 1, src[n], [q for q in recv[n] if not flow.still(n, q, src[n])]) if n != "GND" else [[l, w, -1, p] for l, w, p in t] for n, t in c["tracks"].items()}
    tint = dict(re.findall(r"(\w+):'(#[0-9a-f]{6})'", re.search(r"TINT=\{(.*?)\}", (HERE / "kicad.js").read_text())[1]))                  # the colours of the layer buttons
    way = paths.build(routes, c, tint); road = roads.build(c, [s["t"][0] if isinstance(s["t"], (list, tuple)) else s["t"] for s in routes["power"]["steps"]])
    index = {n: i for i, n in enumerate(names)}; ends = {index[n]: [[".".join(p) for p in q[n]] for q in (src, recv)] for n in names}
    sig, feed, parts = links.build(nets, src, recv, supply)
    raw = json.dumps(dict(book=bk, nets=names, names=NAMES, copper=c, ends=[ends[i] for i in range(len(names))], paths=way, roads=road, walks=short(routes, index), map=links.data(sig, feed, parts, index, routes), rails=rails.data(nets, src, supply, index)), separators=(",", ":"), ensure_ascii=False).encode(); z = base64.b64encode(zlib.compress(raw, 9)).decode()
    print(f"viewer: {len(bk['pages'])} sheets, {len(names)} nets, {len(c['parts'])} parts, sheets and board agree with the netlist, {len(z) / 1024:.0f} KB")
    return z, set(names), links.figure(sig, feed)


if __name__ == "__main__" and sys.argv[1:2] == ["--copper"]:
    Path(sys.argv[3]).write_text(json.dumps(copper(sys.argv[2])))
    sys.exit()
