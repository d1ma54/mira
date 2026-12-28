"""Build docs/atlas/afe.html: python3 docs/atlas/afe/build.py [netlist.xml]

Needs KiCad for the netlist (kicad-cli). Every schematic figure is compared with the netlist, every part of the board
must have an explanation in parts.py, otherwise the build stops. board.json comes from board.py (needs pcbnew).
"""
import json
import re
import subprocess
import sys
import tempfile
from html import escape, unescape
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import calc, circuits, graphics, nets, parts, signals, walks     # noqa: E402
from sch import Netlist, rus                              # noqa: E402

HOT = """<script type="module">const h=self.claude?.hot,$=i=>document.getElementById(i),v=e=>/checkbox|radio/.test(e.type)?e.checked:e.value,was={},t={},L=new Promise(r=>addEventListener('DOMContentLoaded',r)).then(()=>document.querySelectorAll('input,textarea,select').forEach(e=>{if(/^[cr]|-o/.test(e.type)||!/[^a-z](file|select-m.*|pass(wd|words?|code|phrase|port)?|pwd|[a-z]*(secret|token)|(api|private)[\\W_]*keys?|cc(n.*)?|(credit|debit)?card(n.*)?|cv[vc]|security[\\W_]*(code|num.*)|ssn|iban|pin(code)?|t?otp|(account|routing)[\\W_]*n(um(ber)?|o)|one-time)[^a-z]/i.test(['',e.type,e.id,e.name,e.autocomplete,e.ariaLabel,e.placeholder,e.labels?.[0]?.textContent,''].join().replace(/[A-Z]+/g,c=>' '+c)))was[e.id]=v(e)}));let n=0;for(const x of['keydown','pointerdown'])addEventListener(x,e=>e.isTrusted&&(n=0),true);addEventListener('input',e=>{t[e.target.id]=1;h?.snapshot(()=>({_:Object.keys(t).filter(i=>i in was&&$(i)).map(i=>[i,was[i],v($(i))]),n:n+1}))},true);h?.ready(async d=>{await L;if((n=d.n|0)<9)d._?.forEach(([i,a,b])=>{const e=$(i),c=e&&v(e);if(e&&was[i]===a&&c!==b)if(b===!!b)e.click();else if(e.value=b,e.value!==b)e.value=c;else for(const x of['input','change'])e.dispatchEvent(new Event(x,{bubbles:true}))})})</script>"""
SECT = {"io": ("io", "Что подать"), "pin": ("power", "Питание"), "pm15": ("power", "Питание"), "buck": ("power", "Питание"), "ldo": ("power", "Питание"), "fpga": ("fpga", "Запуск"), "regs": ("regs", "Регистры"),
        "bus": ("dac", "ЦАП"), "dac": ("dac", "ЦАП"), "amp": ("amp", "Усилитель"), "line": ("line", "Линия"), "cur": ("cur-m", "Ток"), "precise": ("precise", "Точный АЦП"), "scope": ("scope", "Осциллограф")}
RU = {"DIMM-288 card edge": "край карты под слот DIMM", "green": "зелёный светодиод", "36R x4": "4 × 36 Ом", "JTAG_1x6": "разъём 1 × 6"}


def value(v):
    return RU.get(v) or rus(v)


def nb(s):
    """Non-breaking space between a number and its unit, in text only."""
    unit = r"(мВт|мкФ|мкГн|нФ|пФ|фА|пА|нА|мкА|мА|А|мВ|В|кОм|МОм|ГОм|мОм|Ом|МГц|кГц|нс|мкс|мс|с|мм|Вт|млн|тысяч|Гбит/с|Мбит/с|Мбит|кбит|бит|дБ|%|°C|пКл|ppm/°C)"
    s = re.sub(rf"(?<=\d) (?={unit}(?![А-Яа-яA-Za-z]))", "\u00a0", s)
    s = re.sub(r"(?<=\d) × (?=[\d])", "\u00a0×\u00a0", s).replace(" шт.", "\u00a0шт.")
    return re.sub(r"(?<=\d)–(?=\d)", "–\u2060", s)


def table(nl, sec):
    out = []
    for name, refs, what, why in parts.ROWS[sec]:
        vals = []
        for r in refs:
            c = nl.comp[r]; t = f"{value(c['value'])}, {parts.package(c['fp'])}"
            if t not in vals:
                vals.append(t)
        n = f", {len(refs)} шт." if len(refs) > 1 else ""
        eye = f'<button type="button" class="see nm" data-part="{refs[0]}" title="Показать {refs[0]} на схеме и плате">{name}</button>'
        out.append(f"<tr><td>{eye}<small>{escape('; '.join(vals))}{n}</small></td><td>{escape(what)}</td><td>{escape(why)}</td></tr>")
    return ('<table class="stack parts"><thead><tr><th>Деталь</th><th>Что делает</th><th>Почему такая</th></tr></thead><tbody>' + "\n".join(out) + "</tbody></table>")


def heads(page):
    """Heading on the left, the text that follows it on the right: wraps a top-level h2/h3 and its paragraphs and lists."""
    return re.sub(r"^(<h([23])>.*?</h\2>)\n((?:<(p|ul|ol)>[^\n]*</\4>\n)+)", lambda m: f'<div class="hd">{m[1]}<div>{m[3]}</div></div>\n', page, flags=re.M)


PANE = """<div class="nvp {0}"><div class="nvtb">{1}<div class="nvz"><button type="button" data-a="out" aria-label="Мельче">−</button><button type="button" data-a="in" aria-label="Крупнее">+</button><button type="button" data-a="fit" data-all="{2}">{2}</button></div></div><div class="nvc"><canvas tabindex="0" role="img" aria-label="{3}, выбранное показано красным"></canvas><canvas class="fl" aria-hidden="true"></canvas><canvas class="fl" aria-hidden="true"></canvas></div>{4}</div>"""
PANES = PANE.format("p1", '<div class="nvs"></div>', "Весь лист", "Лист схемы", "") + "\n" + PANE.format("p2", '<div class="nvd" role="group" aria-label="Сторона платы"><button type="button" data-f="0" aria-pressed="true">Лицевая<small></small></button><button type="button" data-f="1" aria-pressed="false">Обратная<small></small></button></div>', "Вся плата", "Плата", '<p class="nvk"></p>')
SHORT = {"power": "Питание", "fpga": "Запуск", "regs": "Регистры", "dac": "ЦАП", "amp": "Усилитель", "line": "Линия", "cur-m": "Ток", "precise": "Точный АЦП", "scope": "Осциллограф", "out": "Наружу"}


def walk(wid, w):
    """a walk: the steps with the texts of channel 0 (tour.js fills in the rest), the sheet and the board"""
    o, g, k = [], None, -1
    for i, s in enumerate(w["steps"]):
        if s["g"] != g:
            g = s["g"]; k += 1; o.append(f"<h4>{g}</h4>" if g else "")
        what, then = s["x"][0]; o.append(f'<details name="w-{wid}" data-g="{k}"{" open" if not i else ""}><summary data-i="{i + 1}">{s["t"]}</summary><div><p>{what}</p><p>{then}</p></div></details>')
    ch = '<label>Канал <select class="wc">' + "".join(f"<option>{n}</option>" for n in range(16)) + "</select></label>" if w["ch"] else ""
    which = '<select class="wq" aria-label="Проход">' + "".join(f'<option value="{i}">{i + 1}. {t}</option>' for i, t in enumerate(SHORT.values())) + "</select>"
    return (f'<div class="walk" id="w-{wid}" data-w="{wid}" data-n="{SHORT[wid]}"><header><h3>{w["title"]}</h3>{which}{ch}<button type="button" class="wx">На весь экран</button></header>\n<div class="wg"><div class="ws">' + "\n".join(o)
            + f'</div><div class="wl nvl" aria-live="polite"></div><div class="wn"><button type="button" class="wb" disabled>Назад</button><span class="wk">1 из {len(w["steps"])}</span><button type="button" class="wf">Дальше</button></div>\n{PANES}</div><p class="nvtip" hidden></p></div>')


def net(n):
    n = n.split("/")[-1] if n.startswith("/") else n
    m = re.match(r"Net-\((\w+?)-", n)
    return "земля" if n == "GND" else "не подключён" if n.startswith("unconnected") else f"внутренний узел у {m[1]}" if m else n


def main():
    xml = sys.argv[1] if len(sys.argv) > 1 else None
    if not xml:
        xml = tempfile.mktemp(suffix=".xml")
        subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o", xml, str(ROOT / "hardware/AFE/MIRA_AFE.kicad_sch")], check=True, capture_output=True)
    nl = Netlist(xml)
    print(parts.check(nl.comp), "parts described")
    c = calc.compute(nl)
    # numbers quoted in the text must stay true
    q = lambda v, want, tol=.006: abs(v / want - 1) < tol or sys.exit(f"text says {want}, schematic gives {v}")
    q(c["ifs"], 2.272e-3); q(c["vfs"], 2.689); q(c["slsb"], 2.954e-3); q(c["vx"], .8313); q(c["lm"][0], 14.97); q(c["lm"][1], 15.01); q(c["buck"][0], 1.1); q(c["buck"][1], 1.8); q(c["worst_va"], 1.242)
    si = graphics.si
    cr = {"ranges": {r["n"]: dict(scope_step_A=c["slsb"] / r["re"], adc_step_A=r["lsb"] / r["re"], tau_s=r["tau"], ta=r["ta"]) for r in c["ranges"]}}
    figs = {f.__name__: (lambda cap, f=f: f(nl).svg(cap)) for f in circuits.ALL}
    figs |= {n: (lambda cap, n=n: getattr(graphics, n)().svg(cap)) for n in ("slot", "tree", "bus", "chain", "states", "stack")}
    figs |= {n: (lambda cap, n=n: getattr(graphics, n)(cr, cap)) for n in ("ranges", "wait")}
    signals.check()
    pins, wires = nets.netlist(xml); routes = walks.build(pins, wires, {r: k["value"] for r, k in nl.comp.items()})
    blob, names, atlas = nets.pack(xml, routes, {r: k["value"] for r, k in nl.comp.items()})
    figs |= {n: (lambda cap, n=n: getattr(signals, n)().svg(cap)) for n in ("origin", "tracepower", "tracepairs", "traceslow", "traceline", "clock", "arm")}

    ohm = lambda v: si(v, "Ом") if v < 1e3 else (f"{v / 1e3:.4g} кОм" if v < 1e6 else f"{v / 1e6:.4g} МОм").replace(".", ",")
    rows = "".join(f"<tr><td>{r['n']}</td><td>{ohm(r['re'])}</td><td>{r['ufs']:.2f} В</td><td>{si(r['tau'], 'с')}</td><td>{si(float(f'{r['short']:.2g}'))}</td></tr>".replace(".", ",") for r in c["ranges"])
    # one measurement: 1 V on 100 kOhm
    code = round((1.0 / c["vfs"] * 16384 + 16383) / 2); n = c["node"](code); i = n["vset"] / 1e5; r = c["ranges"][1]; f = i * r["re"]; out = n["vset"] + i * calc.RON_LINE + f
    d = lambda v, k=3: f"{v:.{k}f}".replace(".", ",")
    shot = [("до старта", "Zynq прислал: каналу 0 дать 1 В, предел 50 мкА, линию подключить. ПЛИС записала пять битов в регистр U220."),
            ("0", f"По TRIG ПЛИС выставляет на шину A код {code} и даёт такт DAC_CLK0. Остальные семь ЦАП шины получат свои коды за следующие 87,5 нс."),
            ("0,04 мкс", f"ЦАП разделил ток: IA = {d(n['ia'] * 1e3, 2)} мА, IB = {d(n['ib'] * 1e3, 2)} мА. На резисторах 499 Ом стало {d(n['va'])} В и {d(n['vb'])} В."),
            ("0,4 мкс", f"U702 вычел одно из другого и усилил: VSET = {d(n['vset'])} В."),
            ("1 мкс", f"U703 поднял свой выход до {d(out)} В. На линии ровно {d(n['vset'])} В, остальное упало на резисторе R709 и ключах. Через ячейку течёт {si(i)}, и весь этот ток прошёл через R709."),
            ("7 мкс", f"U707 показывает I_FAST = {d(f)} В. Осциллограф видит {round(f / c['slsb'])} ступенек от середины шкалы, по {si(c['slsb'] / r['re'])} каждая."),
            ("0,14 мс", f"Точный АЦП показывает то же самое намного мельче: {round(f / r['lsb'])} ступенек по {si(r['lsb'] / r['re'])}."),
            ("дальше", "Поправки из EEPROM превращают ступеньки в амперы: ноль, сопротивление ключа, неравенство резисторов."),
            ("в конце", "ЦАП возвращается к нулю, регистр отключает линию и той же записью включает предел 5 нА.")]
    shot = "".join(f"<li><b>{a}</b><span>{escape(b)}</span></li>" for a, b in shot)
    tx = ", ".join(f"{a}–{b}" for a, b in sorted(tuple(sorted(p["n"] for p in graphics.BOARD["pads"] if re.search(rf"/TX{k}_[PN]$", p["net"]))) for k in range(8)))

    groups, plist, vals, bom = [], {}, [], {}
    for sec, rs in parts.ROWS.items():
        for name, refs, what, why in rs:
            groups.append([*SECT[sec], nb(what), nb(why)])
            for ref in refs:
                k = nl.comp[ref]; val = [nb(value(k["value"])), nb(parts.package(k["fp"])), k["lcsc"]]
                if val not in vals:
                    vals.append(val)
                pins = nl.pins.get(ref, {})
                plist[ref] = [len(groups) - 1, vals.index(val), ", ".join(f"{p} — {net(x)}" for p, x in sorted(pins.items(), key=lambda t: int(t[0]) if t[0].isdigit() else 0)) if len(pins) <= 6 else 0]
                b = bom.setdefault(tuple(val), [0, []]); b[0] += 1
                if SECT[sec][1] not in b[1]:
                    b[1].append(SECT[sec][1])
    brow = "".join(f"<tr><td>{escape(v)}</td><td>{escape(p)}</td><td>{x[0]}</td><td>{l or 'нет'}</td><td>{', '.join(x[1])}</td></tr>" for (v, p, l), x in sorted(bom.items(), key=lambda t: -t[1][0]))
    assert sum(x[0] for x in bom.values()) == len(nl.comp)
    data = dict(vfs=c["vfs"], ifs=c["ifs"], slsb=c["slsb"], ronl=calc.RON_LINE, ranges=[{k: r[k] for k in ("n", "fs", "re", "lsb", "tau", "ta")} for r in c["ranges"]], groups=groups, values=vals, parts=plist)

    top = max(n for *_, n in parts.roles())
    roles = "".join(f'<div><b>{a}</b><i style="width:{n / top * 100:.1f}%"></i><strong>{n}</strong><span>{escape(b)}</span></div>' for a, b, n in sorted(parts.roles(), key=lambda t: -t[2]))

    page = heads((HERE / "page.html").read_text()); left = dict(routes[0])
    page = re.sub(r"\{\{sig:(\w+)\}\}", lambda m: signals.blocks(m[1], tx, names), page).replace("{{lengths}}", signals.lengths()).replace("{{fixes}}", signals.fixes())
    page = re.sub(r"\{\{fig:(\w+)\|(.*?)\}\}", lambda m: figs.pop(m[1])(m[2]), page)
    page = re.sub(r"\{\{walk:([\w-]+)\}\}", lambda m: walk(m[1], left.pop(m[1])), page).replace("{{map}}", atlas).replace("{{panes}}", PANES)
    assert not left, f"walks without a place {list(left)}"; assert re.findall(r'id="w-([\w-]+)"', page) == list(SHORT) == list(routes[0]), "the order of the walks"
    used = set()
    page = re.sub(r"\{\{rows:(\w+)\}\}", lambda m: (used.add(m[1]), table(nl, m[1]))[1], page)
    assert used == set(parts.ROWS), set(parts.ROWS) - used
    assert not figs, f"unused figures {list(figs)}"
    for k, v in dict(roles=roles, tx=tx, ranges=rows, shot=shot, bom=brow, nbom=len(bom)).items():
        page = page.replace("{{" + k + "}}", str(v))
    full = {n.split("/")[-1]: n for n in names if not re.match(r"/Channels/CH\d+/", n)} | {n: n for n in names}                    # every net and part a button or a figure offers must exist
    page = re.sub(r'data-see="([^"]+)"', lambda m: 'data-see="' + escape("|".join(full[n] for n in unescape(m[1]).split("|"))) + '"', page)
    offered = re.findall(r'data-part="([^"$]+)"', page); assert set(offered) <= set(plist), set(offered) - set(plist)
    print(f"viewer: {page.count('data-see=')} places open a net, {len(offered)} open a part")
    head, body = page.split("<body>", 1); body, script = body.split("\n<script>\n", 1)
    body = "".join(x if x.startswith("<") else nb(x) for x in re.split(r"(<[^>]*>)", body))
    page = head + "<body>" + body + "\n<script>\n" + script.replace("{{data}}", json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("],", "],\n", 0)).replace("{{tour}}", json.dumps(SHORT, ensure_ascii=False)).replace("{{viewer}}", (HERE / "viewer.js").read_text().rstrip() + "\n\n" + (HERE / "tour.js").read_text().rstrip() + "\n\n" + (HERE / "kicad.js").read_text().rstrip()).replace("{{hot}}", HOT)
    assert "{{" not in page, re.findall(r"\{\{.{0,30}", page)[:5]
    page = page.replace("<!--nvd-->", f'<script type="text/plain" id="nvd">{blob}</script>')
    dst = HERE.parent / "afe.html"
    dst.write_text(page)
    print(dst, f"{len(page.encode()) / 1024:.0f} KB,", len(groups), "explanations,", len(bom), "lines in the parts list")


if __name__ == "__main__":
    main()
