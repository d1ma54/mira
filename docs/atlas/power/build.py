"""Build docs/atlas/power.html, the atlas of the Power card: PYTHONPATH=... /usr/bin/python3 docs/atlas/power/build.py [netlist.xml]

The engine is that of the AFE atlas (../afe: sheets, copper, ways, scripts of the page); here stands only what the Power card says about itself:
walks_*.py - the steps and why every part is here, data.py - supplies, blocks, roles, page.html - the text, subst.py - the few words of the scripts that spoke of the AFE.
The build stops when a net or a part is without words, when the sheets, the board and the netlist disagree, or when the drawn arrows differ from the wires."""
import collections
import json
import re
import subprocess
import sys
import tempfile
from html import escape, unescape
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(HERE.parent / "afe")]
import data, links, nets, paths, rails, roads, say, subst, walks, why     # noqa: E402
from sch import Netlist, rus                                             # noqa: E402
from shell import HOT, heads, nb, walk                                   # noqa: E402

RU = {"DIMM-288 card edge": "край карты под слот DIMM", "green": "зелёный светодиод", "red": "красный светодиод", "SWD": "разъём 1 × 6", "WD off": "перемычка", "10k NTC": "10 кОм, терморезистор", "12V": "стабилитрон на 12 В",
      "100u poly": "100 мкФ полимерный", "100u 35V": "100 мкФ 35 В", "2.2 DNP": "2,2 Ом, не установлен", "470p DNP": "470 пФ, не установлен", "10m 1%": "10 мОм 1 %", "25m 1%": "25 мОм 1 %"}
PACK = (("CP_Elec_6.3x7.7", "банка 6,3 × 7,7 мм"), ("DIMM288", "288 контактов"), ("D_SMA", "SMA"), ("D_SMB", "SMB"), ("D_SOD-123", "SOD-123"), ("LQFP-64", "LQFP-64, 10 × 10 мм"), ("L_Changjiang", "11,5 × 10 мм"), ("L_Sunlord_SWPA4030S", "4 × 4 мм"),
        ("L_Sunlord_SWPA6045S", "6 × 6 мм"), ("L_TaiTech", "13,5 × 12,5 мм"), ("MSOP-10", "MSOP-10"), ("PinHeader", "шаг 1,27 мм"), ("SOIC-14", "SOIC-14"), ("SOIC-8", "SOIC-8"), ("SOT-23-6", "SOT-23-6"), ("SOT-23", "SOT-23"), ("SolderJumper", "две площадки"),
        ("TI_LM76005", "WQFN-30, 6 × 4 мм"), ("TI_RPM0026A", "VQFN-26, 3,5 × 4 мм"), ("TO-252", "TO-252"), ("TSSOP-14", "TSSOP-14"), ("Texas_DRB0008A", "VSON-8, 3 × 3 мм"), ("VQFN-24", "VQFN-24, 4 × 4 мм"))


def value(v):
    return RU.get(v) or rus(re.sub(r"(\d)V\b", r"\1 В", re.sub(r"(\d)A\b", r"\1 А", v)))


def package(fp):
    m = re.match(r"(?:R|C|LED)_(\d{4})_", fp); return m[1] if m else next(b for a, b in PACK if fp.startswith(a))


def setup(W):
    """what the modules of the AFE atlas know about their card is replaced by the Power card"""
    nets.NAMES, nets.TITLE = data.NAMES, data.TITLE
    rails.RAILS = data.RAILS
    paths.LINES, paths.FACTS, paths.BEHIND = {}, {}, {}
    roads.SUPPLY, roads.SERIES, roads.MAIN_TOO = set(), set(), set(data.SHUNTS)
    links.BLOCKS, links.TOP = data.BLOCKS, 48; links.INDEX = {(re.match(r"[A-Z]+", r)[0], int(re.search(r"\d+", r)[0])): k for k, v in data.BLOCKS.items() for r in data.refs(v[2])}
    walks.W = collections.OrderedDict((k, (d["title"], "", [(g, [(s["t"], s["spec"], s["what"], s["then"]) for s in S]) for g, _, S in d["groups"]])) for k, d in W.items())
    of = lambda key: {k: {s["t"]: s[key] for _, _, S in d["groups"] for s in S} for k, d in W.items()}
    why.BEFORE, why.WHAT, why.WHERE = of("b"), of("z"), of("l"); why.CHANNELS = {}; why.FRAME = {}; why.RIGHT = {}; why.PARTLY = say.partly(); why.ROLE = data.ROLE
    why.WHY = {k: dict(about=d["about"], groups=collections.OrderedDict((g, (text, "")) for g, text, _ in d["groups"]), steps=of("w")[k]) for k, d in W.items()}
    why.PARTS = {k: {s["t"]: s["k"] for _, _, S in d["groups"] for s in S if s["k"]} for k, d in W.items()}; why.check = lambda W: None


def steps(W):
    return {k: [s for _, _, S in d["groups"] for s in S] for k, d in W.items()}


def all_roads(W, pins):
    """the ways to compute: for every step with a road, to its parts on that net"""
    def build(c, routes):
        jobs = []
        for w, S in steps(W).items():
            for i, s in enumerate(S):
                for k, (src, net, name, parts, through) in enumerate(s["road"]):
                    P = parts.split() or [r for p, _, _ in s["w"] for r in p.split() if r != src and net in pins[r].values()]; assert P and src in pins and net in pins[src].values(), (w, s["t"], src, net)
                    jobs.append((f"{w}|{i}", 0, k, (src, net, name, P, bool(s["local"]), tuple(through.split()))))
                    for j, (_, _, refs) in enumerate(s["k"]):                     # the same way, only to the parts of one group
                        G = [r for r in P if r in refs.split()]
                        if G:
                            jobs.append((f"{w}|{i}:{j}", 0, k, (src, net, name, G, False, tuple(through.split()))))
        got = roads.search(c, jobs); out = collections.defaultdict(dict)
        for k, v in got.items():
            w, i = k.split("|"); out[w][i] = v
        return dict(out)
    return build


def rows(W, comp):
    """the tab «Детали»: every part once, with the words of the step that says most about it; parts that share the words and the work stand in one row"""
    best = {}
    for w, S in steps(W).items():
        for i, s in enumerate(S):
            for refs, what, reason in s["w"]:
                R = refs.split()
                for r in R:
                    if r in data.MAIN and data.MAIN[r] != s["t"]:
                        continue
                    n = (bool(reason), -len(R) if len(R) > 6 else 0, len(what) + len(reason))
                    if r not in best or n > best[r][0]:
                        best[r] = (n, w, i, what, reason)
    assert set(data.MAIN) <= set(best); out, order = collections.OrderedDict(), {k: i for i, k in enumerate(data.BLOCKS)}; own = {r: k for k, v in data.BLOCKS.items() for r in data.refs(v[2])}
    for r in sorted(comp, key=lambda r: (order[own[r]], "JUQDLRCT".find(r[0]), int(re.search(r"\d+", r)[0]))):
        _, w, i, what, reason = best[r]; kind = data.ROLE.get(r) or ("конденсатор" if r[0] == "C" else "резистор"); out.setdefault((own[r], kind, what, reason), [w, i, []])[2].append(r)
    return [(b, kind, what, reason, *v) for (b, kind, what, reason), v in out.items()]


def main():
    xml = sys.argv[1] if len(sys.argv) > 1 else None
    if not xml:
        xml = tempfile.mktemp(suffix=".xml")
        subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o", xml, str(ROOT / "hardware/Power/MIRA_Power.kicad_sch")], check=True, capture_output=True)
    nl = Netlist(xml); comp = {r: k for r, k in nl.comp.items()}; W = say.load(); setup(W); pins, wires = nets.netlist(xml); val = {r: k["value"] for r, k in comp.items()}
    ver = json.loads((ROOT / "hardware/Power/MIRA_Power.kicad_pro").read_text())["text_variables"]["VERSION"]
    routes = walks.build(pins, wires, val); said = {r for S in steps(W).values() for s in S for p, _, _ in s["w"] for r in p.split()}; assert said == set(comp), ("parts without words", set(comp) ^ said)
    works = [r for q in data.WORKS for r in data.refs(q[2])]; assert sorted(works) == sorted(comp), set(works) ^ set(comp)
    for w, S in steps(W).items():
        for i, s in enumerate(S):                                              # the flags of a step for the scripts: its own supply only, every small part a goal, two ways apart
            y = routes[0][w]["steps"][i]["y"]; y.update({k: 1 for k, on in (("s", s["own"]), ("lo", s["local"]), ("ap", s["apart"])) if on})
    # the step of a walk that explains an arrow of the map: the first one that shows the most of its wires
    src = routes[1]; recv = {n: nets_ends(n, src, routes[2], pins, wires, val) for n in src}; own = {r: k for k, v in data.BLOCKS.items() for r in data.refs(v[2])}
    def where(a, b, fed=False):
        N = {n for n in src if n != "GND" and (n in data.NAMES) == fed and any(own[r] == a for r, _ in src[n]) and any(own[r] == b for r, _ in recv[n])}; assert N, (a, b, "no wire")
        return max(((len({n for v in s["v"] for n, *_ in v} & N), -k, w, i) for k, (w, i, s) in enumerate((w, i, s) for w in routes[0] for i, s in enumerate(routes[0][w]["steps"]))))[2:]
    links.LINKS = [(*q, where(*q[:2])) for q in data.LINKS]; links.SUPPLY = [(*q[:3], where(*q[:2], True)) for q in data.SUPPLY]
    roads.build = all_roads(W, pins)
    blob, names, atlas = nets.pack(xml, routes, val, ROOT / "hardware/Power/MIRA_Power.kicad_sch", ROOT / "hardware/Power/MIRA_Power.kicad_pcb")
    atlas = re.sub(r'(viewBox="-20 0 \d+) \d+"', r'\1 532"', atlas)

    strip = lambda t: nb(t.replace("{", "").replace("}", "")); vals, plist, groups, bom, tab = [], {}, [], {}, collections.defaultdict(list); short = {k: d["short"] for k, d in W.items()}
    R = rows(W, comp); used = collections.Counter()
    for b, kind, what, reason, w, i, refs in R:
        title = " ".join(data.BLOCKS[b][0]); sect = data.BLOCKS[b][3]; name = f"{kind[0].upper() + kind[1:]}, {refs[0] if len(refs) == 1 else refs[0] + ' и ещё ' + str(len(refs) - 1)}"
        reason = reason or "Отдельной причины в журнале нет: обычное решение для такого места."; row = []
        for r in refs:
            v = [nb(value(val[r])), nb(package(comp[r]["fp"])), comp[r]["lcsc"]]
            if v not in vals:
                vals.append(v)
            plist[r] = [len(groups), vals.index(v)]; q = bom.setdefault(tuple(v), [0, []]); q[0] += 1; q[1].append(short[sect]) if short[sect] not in q[1] else None
            if (t := ", ".join(x for x in v[:2] if x)) not in row:
                row.append(t)
        groups.append([sect, short[sect], strip(what), strip(reason), name, title]); eye = "".join(f'<button type="button" class="see nm" data-part="{r}" title="Показать {r} на схеме и плате">{r}</button>' for r in refs[:1]); more = f"<small>{', '.join(refs[1:])}</small>" if len(refs) > 1 else ""
        tab[b].append(f"<tr><td>{eye}{more}<small>{escape(kind)}. {escape('; '.join(row))}</small></td><td>{escape(strip(what))}</td><td>{escape(strip(reason))}</td></tr>")
    tables = {b: '<table class="stack parts"><thead><tr><th>Деталь</th><th>Что делает</th><th>Почему такая</th></tr></thead><tbody>' + "\n".join(v) + "</tbody></table>" for b, v in tab.items()}
    brow = "".join(f"<tr><td>{escape(v)}</td><td>{escape(p)}</td><td>{x[0]}</td><td>{l or 'нет'}</td><td>{', '.join(x[1])}</td></tr>" for (v, p, l), x in sorted(bom.items(), key=lambda t: -t[1][0])); assert sum(x[0] for x in bom.values()) == len(comp)
    byref = {r: plist[r][0] for r in comp}; kinds = [[t, nb(what), sorted({byref[r] for r in data.refs(q)}), [r for r in data.refs(q)]] for t, what, q in data.WORKS]
    top = max(len(k[3]) for k in kinds); bars = "".join(f'<div><b>{t}</b><i style="width:{len(q) / top * 100:.1f}%"></i><strong>{len(q)}</strong><span>{escape(what)}</span></div>' for t, what, _, q in sorted(kinds, key=lambda k: -len(k[3])))
    blocks = dict(short=data.ROLE, groups=groups, values=vals, parts=plist, roles=kinds)

    full = (HERE.parent / "afe/page.html").read_text(); head = full[:full.index("<body")]; shell = full[full.index("<body"):full.index('\n<div class="band steel"><div class="in hero">')]
    text = (HERE / "page.html").read_text(); m = re.match(r"<!--title: (.*?)-->\n<!--search: (.*?)-->\n", text); text = text[m.end():]
    head = re.sub(r"<title>.*?</title>", f"<title>{m[1]}</title>", head); head = re.sub(r'(name="claude:search" content=")[^"]*', lambda q: q[1] + m[2], head); assert "FB101" in shell; shell = shell.replace("FB101", "U201"); assert "FB101" not in shell
    left = dict(routes[0]); B = nets_board(); assert f"деталей {B['front']} с лицевой стороны и {B['back']} с обратной, переходов между слоями {B['vias']}." in text, B
    page = heads(text); page = re.sub(r"\{\{walk:([\w-]+)\}\}", lambda m: walk(m[1], left.pop(m[1])), page); assert not left, list(left)
    page = re.sub(r"\{\{rows:(\w+)\}\}", lambda m: tables.pop(m[1]), page); assert not tables, list(tables)
    for k, v in dict(map=atlas, roles=bars, bom=brow, nbom=len(bom), version=ver, parts=len(comp), nets=len(names), nroles=data.count_words(len(data.WORKS))).items():
        page = page.replace("{{" + k + "}}", str(v))
    page = re.sub(r"\{([A-Z]+\d+)\}", lambda m: f'<button type="button" class="see nm in" data-part="{m[1]}">{m[1]}</button>', page)
    real = {n.split("/")[-1]: n for n in names} | {n: n for n in names}; page = re.sub(r'data-see="([^"]+)"', lambda m: 'data-see="' + escape("|".join(real[n] for n in unescape(m[1]).split("|"))) + '"', page)
    offered = re.findall(r'data-part="([^"$]+)"', page); assert set(offered) <= set(plist), set(offered) - set(plist)
    ids = set(re.findall(r'\bid="([\w-]+)"', page)); assert {g[0] for g in groups} <= ids and set(re.findall(r'href="#([\w-]+)"', page)) <= ids, ({g[0] for g in groups} | set(re.findall(r'href="#([\w-]+)"', page))) - ids
    body = "".join(x if x.startswith("<") else nb(x) for x in re.split(r"(<[^>]*>)", shell + "\n" + page))
    word = data.count_words(len(data.WORKS)); js = subst.scripts(word, len(comp)).replace("{{version}}", ver); assert "{{version}}" not in js; D = re.sub(r"(?<=\d) (?=(?:В|мА|А|мкФ|нФ|пФ|мм|Ом|кОм|МОм|МГц|Гц|мВт|Вт|%)(?![а-яёА-ЯЁ\w]))", "\u00a0", json.dumps(blocks, ensure_ascii=False, separators=(",", ":"))).replace("],", "],\n")
    script = ("<script>\n{\nconst D=" + D + ";\nconst $=i=>document.getElementById(i);\nconst esc=s=>String(s).replace(/[&<>\"']/g,c=>'&#'+c.charCodeAt(0)+';');\n"
              "const wide=new ResizeObserver(L=>{for(const e of L)if(e.target.clientWidth)e.target.closest('figure').classList.toggle('wide',e.target.scrollWidth>e.target.clientWidth+4)});document.querySelectorAll('figure .scroll').forEach(e=>wide.observe(e));\n"
              "const TOUR=" + json.dumps({k: [d["short"], d["title"], 0] for k, d in W.items()}, ensure_ascii=False) + ";\n" + js + "\n}\n</script>")
    out = head + body + f'\n<script type="text/plain" id="nvd">{blob}</script>\n' + script + "\n" + HOT + "\n</body></html>\n"; assert "{{" not in head + body, re.findall(r"\{\{.{0,30}", head + body)[:5]
    out = out.replace("</style>", ".see.nm.in{display:inline;min-height:0;font:inherit;font-weight:600}</style>", 1)
    dst = HERE.parent / "power.html"; dst.write_text(out)
    print(dst, f"{len(out.encode()) / 1024:.0f} KB, {len(comp)} parts in {len(groups)} rows, {len(names)} nets, {sum(map(len, steps(W).values()))} steps, {len(bom)} lines in the parts list")


def nets_ends(n, src, main, pins, wires, val):
    import flow
    return flow.ends(n, src[n], main.get(n), pins, wires, val, set(data.NAMES)) if src[n] else []


def nets_board():
    """sides and vias of the board, read as text: both layouts of the file"""
    t = (ROOT / "hardware/Power/MIRA_Power.kicad_pcb").read_text(); f = re.findall(r'\(footprint "[^"]*"\s*(?:\(locked yes\)\s*)?\(layer "([FB])\.Cu"\)', t)
    return dict(front=f.count("F"), back=f.count("B"), vias=len(re.findall(r"\(via\b", t)))


if __name__ == "__main__":
    main()
