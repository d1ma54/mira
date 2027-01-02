"""Build docs/atlas/power.html: python3 docs/atlas/power/build.py [netlist.xml]

pages.py and s_*.py hold the pages: drawings planned by hand (draw.py, symbols from KiCad), places on the board (face.py), words (words.py for the parts).
The build stops when a drawing disagrees with the netlist, when words stand on wires or on each other, and when a part of the card is on no page or has no words."""
import base64
import json
import multiprocessing
import os
import re
import subprocess
import sys
import tempfile
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import circuit, draw, face, how, kicad, tones, near                                                 # noqa: E402

ROOT = HERE.parents[2]; CARD = Path(os.environ.get("CARD", ROOT / "hardware/Power")); TMP = Path(tempfile.gettempdir())
PACK = (("CP_Elec_6.3x7.7", "банка 6,3 × 7,7 мм"), ("DIMM288", "288 контактов"), ("D_SMA", "SMA"), ("D_SMB", "SMB"), ("D_SOD-123", "SOD-123"), ("D_SOD-323", "SOD-323"), ("Fuse_1206", "1206"), ("TI_DDA0008", "SO-8 с площадкой для тепла"), ("LQFP-64", "LQFP-64, 10 × 10 мм"), ("L_Changjiang", "11,5 × 10 мм"), ("L_Sunlord_SWPA4030S", "4 × 4 мм"),
        ("L_Sunlord_SWPA6045S", "6 × 6 мм"), ("L_TaiTech", "13,5 × 12,5 мм"), ("MSOP-10", "MSOP-10"), ("PinHeader", "шаг 1,27 мм"), ("SOIC-14", "SOIC-14"), ("SOIC-8", "SOIC-8"), ("SOT-23-6", "SOT-23-6"), ("SOT-23", "SOT-23"), ("SolderJumper", "две площадки"),
        ("TI_LM76005", "WQFN-30, 6 × 4 мм"), ("TI_RPM0026A", "VQFN-26, 3,5 × 4 мм"), ("TO-252", "TO-252"), ("TSSOP-14", "TSSOP-14"), ("Texas_DRB0008A", "VSON-8, 3 × 3 мм"), ("VQFN-24", "VQFN-24, 4 × 4 мм"))


def package(fp):
    m = re.match(r"(?:R|C|LED)_(\d{4})_", fp); return m[1] if m else next((b for a, b in PACK if fp.startswith(a)), fp.split("_")[0])


def words_of(p):
    """the line under the text: what the unusual words of this page mean"""
    import pages
    g = pages.glossary(p); return '<p class="gl">' + " ".join(f"<span><b>{w}</b>: {x}.</span>" for w, x in g) + "</p>" if g else ""


def else_(t):
    """on the picture of the board: the parts of this page that stand elsewhere on the card"""
    return f'<p class="else">{re.sub(r"(?:C|R|RN|L|D|Q|U|TP|F|J)[0-9]{3}(?:–[A-Z]+[0-9]{3})?", lambda m: f"<b>{m[0]}</b>", escape(tie(t)))}.</p>' if t else ""


UNIT = re.compile(r"(?<=\d) (?=(?:[мкнп]?[АВ]|[мкМ]?Ом|[мнп]к?Ф|мкГн|м?к?с|секунд\w*|[кМ]?Гц|[мк]?Вт|мм|%)(?![а-яё]))|(?<=[\s(«][вксуоаияВКСУОАИЯ]) |(?<=[\s(«]не) ")


def tie(t):
    """a number keeps its unit, a short word keeps the word after it: they stay on one line"""
    return UNIT.sub("\u00a0", t)


def much(V):
    """the values of parts that do the same work: one value and how many, or one under another"""
    return escape(V[0]) if len(V) == 1 else f"{len(V)} по {escape(V[0])}" if len(set(V)) == 1 else "<br>".join(f"{V.count(v)} по {escape(v)}" if V.count(v) > 1 else escape(v) for v in dict.fromkeys(V))


ORDER = "U Q L D F J TH R RN C TP".split()                            # the list of all parts: what works stands first, what helps it after
LETTERS = (("U", "микросхема"), ("Q", "транзистор"), ("L", "дроссель"), ("D", "диод или огонёк"), ("J", "разъём"), ("TH", "датчик тепла"), ("R, RN", "резистор"), ("C", "конденсатор"), ("TP", "место для щупа"))


def main():
    import words
    xml = Path(sys.argv[1]) if len(sys.argv) > 1 else TMP / "mira_power.xml"
    if len(sys.argv) < 2:
        subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o", str(xml), str(CARD / "MIRA_Power.kicad_sch")], check=True, capture_output=True)
    see = subprocess.run(["/usr/bin/python3", str(ROOT / "tools/kicad/atlas/parts.py"), "--check", str(CARD / "MIRA_Power.kicad_pcb")], capture_output=True, text=True)    # a part without its drawing is only pads on the board
    if see.returncode:
        sys.exit((see.stdout.strip() or see.stderr[-400:]) + "\nrun tools/kicad/atlas/parts.py on the board")
    draw.Sheet.lib = kicad.Lib(CARD); draw.Sheet.pins_of, draw.Sheet.nets_of = kicad.netlist(xml); draw.Sheet.tone = staticmethod(tones.tone)
    c = face.load(Path(os.environ.get("BOARD", CARD / "MIRA_Power.kicad_pcb")), TMP / "mira_power_copper.json"); brd = face.Board(c); ver = json.loads((CARD / "MIRA_Power.kicad_pro").read_text())["text_variables"]["VERSION"]
    feet = {x.get("ref"): (x.findtext("footprint") or "").split(":")[-1] for x in kicad.ElementTree.parse(xml).getroot().iter("comp")}
    import b_places, pages                                                      # the drawings are made when they are imported: only now they know the symbols
    todo = [(i, j) for i, p in enumerate(pages.PAGES) for j in range(len(p.get("brd", [])))]; global one

    def one(q):
        p = pages.PAGES[q[0]]; g = near.Near(brd); svg = g.show(p, p["brd"][q[1]]); return svg, g.bad, list(g.elsewhere)
    for p in pages.PAGES:                                                       # the sheets first: they tell the pictures of the board which nets they have
        if p.get("sch"):
            p["svg"] = p["sch"].finish()
    with multiprocessing.get_context("fork").Pool(min(4, os.cpu_count() or 1)) as pool:
        drawn = dict(zip(todo, pool.map(one, todo, chunksize=1)))
    C = circuit.draw(CARD, draw.Sheet.pins_of, tones.tone); stems = list(circuit.NAMES); assert set(C) == set(stems)

    def place(k, refs, nets):
        """where the circuit of a page stands: [sheet, its box, the box to start at, the parts that are bright, the wires that are bright, sheets where the rest of it stands]"""
        if k not in how.HOW:
            return None
        at, go, _ = how.HOW[k]; at = at.split(); more = sum(int(q[1:]) for q in at if q[0] == "_"); at = [q for q in at if q[0] != "_"]; bare = lambda q: re.match(r"[A-Z]+\d+", q)[0]; full_ = at; at = [bare(q) for q in at]; own = list(dict.fromkeys([*refs, *at])); miss = [r for r in at if not any(r in C[s][2] for s in stems)]; assert not miss, (k, miss)
        i = max(range(len(stems)), key=lambda i: sum(r in C[stems[i]][2] for r in at)); B = C[stems[i]][2]; go = go.split(); assert all(bare(q) in B for q in go), (k, go)

        def boxes(q):
            r, end = bare(q), q[len(bare(q)):]; L = B.get(r, []); L = [b for b in L if b[5] == end] if end.isalpha() else [b for b in L if not b[4]] or L; assert L, (k, q)
            return [[b[0], b[1], b[2], min(b[3], b[1] + 22)] if end == "^" else [max(b[0], b[2] - 16), b[1] + 12, b[2], b[3] - 12] if end == ">" else b for b in L]
        full = lambda R, more=0: (lambda q: [min(b[0] for b in q), min(b[1] for b in q), max(b[2] for b in q), max(b[3] for b in q) + more])([b for q in R if bare(q) in B for b in boxes(q)])
        touch = {}
        for (r, _), n in draw.Sheet.pins_of.items():
            if r in own and n != "GND" and not n.startswith("unconnected-"):
                touch.setdefault(n, set()).add(r)
        told = set(re.findall(r"[A-Z][A-Z0-9_]*_[A-Z0-9_]+", " ".join(how.HOW[k][2])))     # a wire that the text names is bright too
        lit = sorted({*(n for n in nets if n != "GND"), *(n for n in draw.Sheet.pins_of.values() if n.split("/")[-1] in told), *(n for n, r in touch.items() if len(r) > 1 or len(own) == 1)}); at = full(full_, more)
        for n, x, y, *b in C[stems[i]][4]:                                         # the name of a wire that ends here is seen too
            if n in lit and at[0] - 14 < x < at[2] + 14 and at[1] - 6 < y < at[3] + 6:
                at = [min(at[0], b[0]), min(at[1], b[1]), max(at[2], b[2]), max(at[3], b[3])]
        return [i, at, full(go), own, lit, [j for j, s in enumerate(stems) if j != i and any(r in C[s][2] for r in own)]]

    SAY = re.compile(r"\b((?:R|C|L)\d{3}) = ([\d,]+) (мОм|Ом|кОм|мкФ|нФ|пФ|мкГн)"); norm = lambda s: s.replace("\u00a0", " ").replace(",", ".")

    def real(k):
        """how the circuit is built; a value in the words must be the value in KiCad"""
        if k not in how.HOW:
            return ""
        out = ""
        for t in how.HOW[k][2]:
            for r, v, u in SAY.findall(t):
                own = norm(draw.value(draw.Sheet.lib.part[r][1])); assert re.match(rf"{re.escape(norm(v))} {u}\b", own), (k, r, v, u, "KiCad has", own)
            t = re.sub(r"(?<=\d) ([+−]) (?=\d)", "\u00a0\\1\u00a0", t); t = re.sub(r" ([—≈=/×]) ", lambda m: "\u00a0" + m[1] + (" " if m[1] in "—×" else "\u00a0"), tie(escape(t)))
            out += "<p>" + re.sub(r"\b((?:RN|TH|TP|[CRLDQUFJ])\d{3})([A-D]?\b)([^ <–]*)", lambda m: f'<span class="nb"><button type="button" class="rf" data-at="{m[1]}">{m[1]}{m[2]}</button>{m[3]}</span>' if m[1] in on else m[0], t) + "</p>"
        return f'<div class="wc">{out}</div>'
    P, html, said, facts_, warn, on = [], "", "", "", [], {r: [] for r in draw.Sheet.lib.part}
    for p in pages.PAGES:
        refs, nets, sch, pics = [], [], "", ""
        if p.get("sch"):
            s = p["sch"]; sch = p["svg"]; warn += [f"{p['k']}: {w}" for w in s.warn]; refs = s.refs; nets = sorted(s.nets, key=lambda n: (tones.tone(n) == "sig", n)); nets = [n for n in p.get("nets", nets) if not n.startswith("unconnected-")]
            for r in refs:
                on[r].append(p["k"])
        else:
            said_ = [q for b in p.get("brd", []) for q in (*b["up"], *b["down"])]; refs = p.get("refs") or [q[0] for q in said_ if isinstance(q[0], str)]; nets = sorted({q[3] or next((n for n, _ in brd.pads[brd.at[q[0]]] if n != "GND"), "GND") for q in said_}, key=lambda n: (tones.tone(n) == "sig", n))
            for r in refs:
                on[r].append(p["k"])
        mine = [drawn[pages.PAGES.index(p), j] for j in range(len(p.get("brd", [])))]; pics = "".join(z for z, *_ in mine); warn += [f"{p['k']}: {n} words on the board picture lie on each other" for _, n, _ in mine if n]; other = ". ".join(dict.fromkeys(q for *_, L in mine for q in L))
        body = "{{list}}" if p.get("list") else f'<div class="pics"><figure class="f-sch">{sch}</figure><figure class="f-brd">{pics}</figure></div>' if sch else f'<div class="pics only"><figure class="f-brd">{pics}</figure></div>'
        sw = f'<div class="sw" role="group" aria-label="Что показать"><button type="button" data-v="sch" title="Простая схема: что происходит в этом месте">Схема</button>{'<button type="button" data-v="cir" title="Настоящая схема KiCad: все детали, ножки и номиналы">Цепь</button>' if p["k"] in how.HOW else ""}<button type="button" data-v="brd" title="Где это на плате">Плата</button></div>' if sch and pics else '<div class="sw two" role="group" aria-label="Что показать"><button type="button" data-v="brd">Плата</button><button type="button" data-v="cir" title="Настоящая схема KiCad: все детали, ножки и номиналы">Цепь</button></div>' if p["k"] in how.HOW else ""
        html += f'<section class="pg" data-k="{p["k"]}" hidden><div class="hd"><h1{' class="lng"' if len(p["title"]) > 42 else ""}>{tie(p["title"])}</h1>{sw}<p class="lead">{tie(p["lead"])}</p></div>{body}</section>'
        facts = "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in p.get("facts", []))
        said += f'<div class="words pw" data-k="{p["k"]}" hidden><div class="wm">{"".join(f"<p>{tie(t)}</p>" for t in p.get("how", []))}{else_(other)}{tie(words_of(p))}</div>{real(p["k"])}</div>'; facts_ += f'<dl class="facts pw" data-k="{p["k"]}" hidden>{facts}</dl>'
        P.append(dict(cir=place(p["k"], refs, nets), k=p["k"], tab=p["tab"], name=p["name"], next=p.get("next", p["name"]), title=p["title"], refs=refs, nets=nets, list=bool(p.get("list"))))
    assert not set(how.HOW) - {p["k"] for p in P}, "circuits without a page"; W = words.load(); miss = [r for r in on if r not in W]; assert not miss, ("parts without words", miss)
    place = {p["k"]: p for p in P}; table = ""                                     # the list: every part under the supply or the task where it works
    for tab, name in pages.TABS[1:] + [("map", "Слот и места для измерения")]:
        own = sorted((r for r in on if next((place[k]["tab"] for k in on[r] if place[k]["tab"] != "map"), "map") == tab), key=lambda r: (ORDER.index(re.sub(r"\d", "", r)), int(re.sub(r"\D", "", r) or 0)))
        same = {}
        for r in own:                                                            # parts that do the same work stand in one line
            same.setdefault(W[r], []).append(r)
        table += f'<h2>{name}</h2><div class="tb">' + "".join(f'<div><p>{" ".join(f"""<button type="button" data-part="{r}">{r}</button>""" for r in R)}</p><i>{much([draw.value(draw.Sheet.lib.part[r][1]) for r in R])}</i><span>{escape(tie(w[0]))}</span></div>' for w, R in same.items()) + "</div>"
    html = html.replace("{{list}}", f'<div class="allbox"><p class="abc">{"".join(f"<span><b>{a}</b> {b}</span>" for a, b in LETTERS)}</p><div class="all">{table}</div><div class="below">↓ Листай вниз: там <b>{", ".join(t if t[0] in "+−" or t == "STOP" else t[0].lower() + t[1:] for _, t in pages.TABS[2:])}</b></div></div>')
    face_of = {q[0]: q for q in c["parts"]}; lonely = [r for r in on if not on[r]]
    if warn or lonely:
        print("\n".join(warn), f"\n{len(lonely)} parts on no page: {' '.join(lonely)}" if lonely else "")
    parts = {r: [draw.value(draw.Sheet.lib.part[r][1]), package(feet[r]), *map(tie, W[r]), face_of[r][1], round((face_of[r][2] + face_of[r][4]) / 200, 2), round((face_of[r][3] + face_of[r][5]) / 200, 2), on[r]] for r in on}
    names = [n for n in draw.Sheet.nets_of if not n.startswith("unconnected-")]; idx = {n: i for i, n in enumerate(names)}; pins = {}
    for (r, _), n in draw.Sheet.pins_of.items():
        if n in idx and idx[n] not in pins.setdefault(r, []):
            pins[r].append(idx[n])
    L = c["layers"]; N = {}
    for n in names:
        m = brd.net(n); big = [0.] * len(L)
        for l, tw, *rest in c["tracks"].get(m, []):
            q = rest[-1]; big[l] += sum(abs(q[i + 2] - q[i]) + abs(q[i + 3] - q[i + 1]) for i in range(0, len(q) - 2, 2)) / 100
        for l, *R in c["areas"].get(m, []):
            big[l] += 1000
        N[n] = [*words.net(n), [i for i, v in enumerate(big) if v], L[max(range(len(L)), key=lambda i: big[i])] if any(big) else None, int(any(c["areas"].get(m, [])))]
    planes = {l for v in c["planes"].values() for l in v}; lay = [l for i, l in enumerate(L) if i not in planes] + ["F.SilkS", "B.SilkS", "F.Fab", "B.Fab", "Edge.Cuts"]
    to = {n: [[r, q] for r, q in sorted(v)] for n, v in draw.Sheet.nets_of.items() if n in idx and n != "GND"}; hop = {}
    for i, s in enumerate(stems):                                               # a wire that goes on on another sheet: where to look for it there
        for n, q in C[s][3].items():
            if n in to and len(to[n]) < 40:
                hop.setdefault(n, {})[i] = [round(v, 1) for v in q[-1]]
    data = dict(to=to, hop={n: v for n, v in hop.items() if len(v) > 1}, sheets=[[circuit.NAMES[s], *[round(v) for v in C[s][1]], {r: [b[:4] for b in B if not b[4]] or [b[:4] for b in B] for r, B in C[s][2].items()}] for s in stems], pages=P, parts=parts, nets=N, names=names, pins=pins, box={r: [v / 100 for v in face_of[r][2:6]] for r in on}, layers=lay, ver=ver)
    css = (HERE / "page.css").read_text()
    for k, f in (("FONT_CYR", "inter-cyr.woff2"), ("FONT_LAT", "inter-lat.woff2")):
        css = css.replace(k, "data:font/woff2;base64," + base64.b64encode((HERE / "font" / f).read_bytes()).decode())
    tabs = "".join(f'<button type="button" data-t="{k}">{t}</button>' for k, t in pages.TABS); out = (HERE / "page.html").read_text()
    for k, v in dict(css=css, tabs=tabs, pages=html, sheets="".join(f'<g id="sh{i}">{C[s][0]}</g>' for i, s in enumerate(stems)), words=said, facts=facts_, data=json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"), js=(HERE / "page.js").read_text()).items():
        out = out.replace("{{" + k + "}}", v)
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "power.html"; dst.write_text(out)
    print(dst, f"{len(out.encode()) / 1024:.0f} KB, {len(P)} pages, {len(on)} parts, {len(names)} nets, version {ver}")


if __name__ == "__main__":
    main()
