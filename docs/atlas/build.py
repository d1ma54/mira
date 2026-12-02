"""Build the MIRA atlas page from the repository data.

    python3 docs/atlas/build.py            ->  docs/atlas/atlas.html

Every figure and table on the page is read from the repo at build time:
  docs/ТЗ.md                     requirement statuses per section
  hardware/*/MIRA_*.kicad_pro    board versions (text variable VERSION), CHANGELOG.md dates
  docs/Слот_AFE.md               AFE card-edge pin assignment
  hardware/AFE/MIRA_AFE.kicad_sch  channel values (through hardware/sim/kicad2spice.py)
  hardware/sim/report.md         simulation results
  docs/Бюджет мощности.md        AFE power per rail
Sections whose boards are not designed yet show their planned dates.
"""
import datetime
import html
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).with_name("atlas.html")
sys.path.insert(0, str(ROOT / "hardware" / "sim"))

e = html.escape
BOARDS = [("AFE", "Карта AFE", "16 каналов и осциллограф тока; 4 одинаковые карты в слотах вокруг сокета"),
          ("Mainboard", "Материнская плата", "слоты карт, короткие трассы до сокета, разъём модуля Zynq"),
          ("Zynq", "Модуль Zynq", "времена импульсов, сбор данных, USB 3; под сокетом"),
          ("Crossbar", "Crossbar", "сменная плата с сокетом под конкретный кроссбар, в центре"),
          ("Forming", "Карта формовки", "±10 В с ограничением тока"),
          ("Power", "Питание", "вход 24 В, промежуточные шины, супервизор STM32G0, аппаратные разрешения")]


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True).stdout.strip()


# ---------- data ----------

def boards():
    out = []
    for key, name, role in BOARDS:
        pro = json.loads(read(f"hardware/{key}/MIRA_{key}.kicad_pro"))
        ver = pro.get("text_variables", {}).get("VERSION", "—")
        log = read(f"hardware/{key}/CHANGELOG.md")
        m = re.search(r"^## [\d.]+ — (\d{4}-\d{2}-\d{2})", log, re.M)
        out.append(dict(key=key, name=name, role=role, ver=ver, date=m.group(1) if m else ""))
    return out


def spec():
    t = read("docs/ТЗ.md")
    sections, items = {}, []
    for m in re.finditer(r"^## (\d+)\. (.+)$", t, re.M):
        sections[m.group(1)] = m.group(2).strip()
    for m in re.finditer(r"^\| (\d+)\.(\d+) \| (.+?) \| ([^|]+) \|$", t, re.M):
        items.append(dict(sec=m.group(1), num=f"{m.group(1)}.{m.group(2)}", text=m.group(3).strip(), st=m.group(4).strip()))
    return sections, items


def pinout():
    s = read("docs/Слот_AFE.md")
    pins = {}
    for m in re.finditer(r"^\| (\d+) \| ([^|]+?) \| (\d+) \| ([^|]+?) \|$", s, re.M):
        pins[int(m.group(1))] = m.group(2).strip()
        pins[int(m.group(3))] = m.group(4).strip()
    return pins


def pin_group(sig):
    if sig == "GND":
        return "gnd", "Земля"
    if re.fullmatch(r"[+-]\d+V\d*", sig):
        return "pwr", "Питание"
    if sig.startswith("LINE"):
        return "line", "Линии каналов"
    if re.match(r"(TX|RX|LINK_CLK|TRIG)", sig):
        return "lvds", "LVDS"
    if sig == "RSVD":
        return "rsvd", "Запас"
    return "ctl", "Управление и I2C"


def channel_values():
    try:
        import kicad2spice as k2s
        nl = k2s.load("hardware/AFE/MIRA_AFE.kicad_sch")
        return {r: nl[r].value for r in ("R701", "R708", "R709", "R710", "R711", "R719", "C705", "C706", "C707", "C724")}
    except Exception as ex:            # no kicad-cli: the diagram still builds, without values
        print("channel values not read:", ex, file=sys.stderr)
        return {}


def sim_report():
    t = read("hardware/sim/report.md")
    head = re.search(r"Сформирован `run.py` ([\d.]+), коммит `(\w+)`", t)
    summary = re.findall(r"^\| ([^|]+?) \| (прошла|не прошла) \| ([^|]+) \|$", t, re.M)
    blocks = {}
    for m in re.finditer(r"^## (.+?)\n(.*?)(?=^## |\Z)", t, re.M | re.S):
        rows = re.findall(r"^\| ([^|]+?) \| ([^|]+?) \| ([^|]*?) \|$", m.group(2), re.M)
        blocks[m.group(1).strip()] = [r for r in rows if r[0] not in ("", "---") and not set(r[0]) <= set("-")]
    return dict(date=head.group(1) if head else "", commit=head.group(2) if head else "", summary=summary, blocks=blocks)


def power():
    t = read("docs/Бюджет мощности.md")
    sec = t.split("## Карта AFE", 1)[1].split("\n## ", 1)[0]
    rows = []
    for m in re.finditer(r"^\| ([+−-][^|]+?) \| ([^|]+) \| ([^|]+) \| ([^|]+) \| ([\d,]+) / ([\d,]+) \|$", sec, re.M):
        rows.append(dict(rail=m.group(1).strip(), src=m.group(2).strip(), load=m.group(3).strip(),
                         typ=float(m.group(5).replace(",", ".")), max=float(m.group(6).replace(",", "."))))
    tot = re.search(r"\*\*Мощность карты\*\* \| \*\*([\d,]+) / ([\d,]+) Вт\*\*", sec)
    return rows, (tot.group(1), tot.group(2)) if tot else None


# ---------- figures ----------

def fig_layout():
    """Instrument plan: four AFE cards in a square around the socket, Zynq under it."""
    w, c = 360, 180
    cards = []
    for i, (x, y, rw, rh, lab) in enumerate([(c - 70, 26, 140, 22, "AFE 1"), (c + 92, c - 70, 22, 140, "AFE 2"),
                                             (c - 70, w - 48, 140, 22, "AFE 3"), (26, c - 70, 22, 140, "AFE 4")]):
        cards.append(f'<rect x="{x}" y="{y}" width="{rw}" height="{rh}" rx="2" class="f-card"/>')
        tx, ty = x + rw / 2, y + rh / 2
        rot = f' transform="rotate(-90 {tx} {ty})"' if rh > rw else ""
        cards.append(f'<text x="{tx}" y="{ty + 4}" class="f-lab"{rot}>{lab} · 16 кан.</text>')
    return f'''<svg viewBox="0 0 {w} {w}" class="fig" role="img" aria-label="План прибора: четыре карты AFE квадратом вокруг сокета">
<rect x="8" y="8" width="{w - 16}" height="{w - 16}" rx="6" class="f-board"/>
<text x="20" y="{w - 18}" class="f-cap">материнская плата</text>
{''.join(cards)}
<rect x="{c - 46}" y="{c - 46}" width="92" height="92" rx="3" class="f-xbar"/>
<rect x="{c - 22}" y="{c - 22}" width="44" height="44" class="f-socket"/>
<text x="{c}" y="{c - 28}" class="f-lab">Crossbar</text>
<text x="{c}" y="{c + 4}" class="f-lab f-small">сокет</text>
<text x="{c}" y="{c + 62}" class="f-cap" text-anchor="middle">под сокетом — модуль Zynq</text>
</svg>'''


def fig_spec(sections, items):
    order = ["решено", "предв.", "открыто"]
    cls = {"решено": "s-done", "предв.": "s-pre", "открыто": "s-open"}
    rows, y = [], 0
    for sec, name in sections.items():
        its = [i for i in items if i["sec"] == sec]
        if not its:
            continue
        x = 0
        segs = []
        for st in order:
            n = sum(1 for i in its if i["st"] == st)
            if n:
                segs.append(f'<rect x="{180 + x * 22}" y="{y}" width="{n * 22 - 2}" height="16" class="{cls[st]}"><title>{e(st)}: {n}</title></rect>')
                x += n
        rows.append(f'<text x="172" y="{y + 12}" class="f-axis" text-anchor="end">{sec}. {e(name)}</text>{"".join(segs)}'
                    f'<text x="{186 + x * 22}" y="{y + 12}" class="f-axis">{len(its)}</text>')
        y += 24
    width = 180 + max(sum(1 for i in items if i["sec"] == s) for s in sections if any(i["sec"] == s for i in items)) * 22 + 40
    return f'<svg viewBox="0 0 {width} {y}" class="fig fig-wide" role="img" aria-label="Статус требований по разделам ТЗ">{"".join(rows)}</svg>'


def fig_pinout(pins):
    step, h, gap_after = 7, 30, 77
    def x_of(i):                       # position along the edge, pin 1 at the left; key gap after 77
        return 10 + (i - 1) * step + (12 if i > gap_after else 0)
    parts = []
    for row, base, y in (("Сторона A, контакты 1–144", 0, 22), ("Сторона B, контакты 145–288", 144, 22 + h + 26)):
        parts.append(f'<text x="10" y="{y - 6}" class="f-axis">{row}</text>')
        for i in range(1, 145):
            sig = pins.get(base + i, "?")
            g, _ = pin_group(sig)
            parts.append(f'<rect x="{x_of(i)}" y="{y}" width="{step - 2}" height="{h}" class="p-{g}"><title>{base + i}: {e(sig)}</title></rect>')
    for i in (1, 20, 77, 78, 144):
        parts.append(f'<text x="{x_of(i) + 2.5}" y="{22 + h + 12}" class="f-tick">{i}</text>')
    kx = x_of(gap_after) + step + 1
    parts.append(f'<text x="{kx + 4}" y="{22 + 2 * h + 44}" class="f-tick">ключ</text>')
    width = x_of(144) + step + 10
    return f'<svg viewBox="0 0 {width} {2 * h + 80}" class="fig fig-wide" role="img" aria-label="Карта контактов разъёма карты AFE">{"".join(parts)}</svg>'


def fig_channel(v):
    val = lambda r: e(v.get(r, "").split(" ")[0]) if v else ""
    boxes = [("ЦАП MS9714", f"14 бит, R701 {val('R701')}", 10), ("TP2582", "масштаб ±2,5 В", 150),
             ("OPA197", "усилитель канала", 290), ("Пределы", "DG212B + резисторы", 430), ("TMUX6112", "линия, SENSE, Hi-Z", 570)]
    p = []
    for title, sub, x in boxes:
        p.append(f'<rect x="{x}" y="30" width="120" height="58" rx="4" class="f-card"/>'
                 f'<text x="{x + 60}" y="54" class="f-lab">{title}</text><text x="{x + 60}" y="74" class="f-cap" text-anchor="middle">{sub}</text>')
    for x in (130, 270, 410, 550):
        p.append(f'<path d="M{x} 59 H{x + 20}" class="f-wire" marker-end="url(#arr)"/>')
    p.append('<path d="M690 59 H730" class="f-wire" marker-end="url(#arr)"/><text x="736" y="63" class="f-lab" text-anchor="start">LINE</text>')
    ranges = [("5 мА", f"{val('R708')} ‖ {val('C724')}"), ("50 мкА", f"{val('R709')} ‖ {val('C705')}"),
              ("500 нА", f"{val('R710')} ‖ {val('C706')}"), ("5 нА", f"{val('R711')}+{val('R719')} ‖ {val('C707')}")]
    for i, (rng, rc) in enumerate(ranges):
        y = 118 + i * 22
        p.append(f'<text x="430" y="{y}" class="f-axis">{rng}</text><text x="490" y="{y}" class="f-mono">{rc}</text>')
    p.append('<path d="M490 88 V102" class="f-wire f-dash"/>')
    p.append('<rect x="150" y="118" width="230" height="44" rx="4" class="f-card f-alt"/>'
             '<text x="265" y="137" class="f-lab">Разностный усилитель тока</text>'
             '<text x="265" y="154" class="f-cap" text-anchor="middle">OPA197, 4 × 10 кОм 0,1 % → I_FAST</text>')
    return ('<svg viewBox="0 0 790 210" class="fig fig-wide" role="img" aria-label="Цепочка канала AFE">'
            '<defs><marker id="arr" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto">'
            '<path d="M0 0 L8 4 L0 8 z" class="f-arrow"/></marker></defs>' + "".join(p) + "</svg>")


def fig_power(rows):
    mx = max(r["max"] for r in rows)
    sc = 380 / mx
    p, y = [], 0
    for r in rows:
        p.append(f'<text x="118" y="{y + 13}" class="f-axis" text-anchor="end">{e(r["rail"])}</text>'
                 f'<rect x="126" y="{y + 2}" width="{r["max"] * sc:.1f}" height="14" class="b-max"><title>макс. {r["max"]:g} Вт</title></rect>'
                 f'<rect x="126" y="{y + 2}" width="{r["typ"] * sc:.1f}" height="14" class="b-typ"><title>тип. {r["typ"]:g} Вт</title></rect>'
                 f'<text x="{132 + r["max"] * sc:.1f}" y="{y + 13}" class="f-mono">{r["typ"]:g} / {r["max"]:g} Вт</text>')
        y += 22
    return f'<svg viewBox="0 0 640 {y}" class="fig fig-wide" role="img" aria-label="Мощность карты AFE по шинам">{"".join(p)}</svg>'


# ---------- page ----------

def table(head, rows, cls=""):
    th = "".join(f"<th>{e(h)}</th>" for h in head)
    tr = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<div class="tbl {cls}"><table><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>'


def build():
    commit, now = git("rev-parse", "--short", "HEAD"), datetime.date.today().strftime("%d.%m.%Y")
    bd, (secs, items), pins, cv, sim = boards(), spec(), pinout(), channel_values(), sim_report()
    prows, ptot = power()
    counts = {s: sum(1 for i in items if i["st"] == s) for s in ("решено", "предв.", "открыто")}
    groups = {}
    for sig in pins.values():
        g, name = pin_group(sig)
        groups.setdefault((g, name), 0)
        groups[(g, name)] += 1

    board_cards = "".join(
        f'<article class="bcard"><div class="bver">{e(b["ver"])}</div><h3>{e(b["name"])}</h3><p>{e(b["role"])}</p>'
        f'<div class="bmeta">{"в работе" if b["ver"] not in ("0.0.1", "—") else "проект создан"} · {e(b["date"])}</div></article>' for b in bd)
    open_items = [i for i in items if i["st"] == "открыто"]
    spec_open = table(["Пункт", "Требование"], [(e(i["num"]), e(i["text"])) for i in open_items]) if open_items else "<p>Открытых пунктов нет.</p>"

    mc = next((v for k, v in sim["blocks"].items() if "Монте-Карло" in k), [])
    steps = next((v for k, v in sim["blocks"].items() if "устойчивость" in k), [])
    sim_sum = table(["Проверка", "Итог"], [(e(n), f'<span class="pill {"ok" if r == "прошла" else "bad"}">{e(r)}</span>') for n, r, _ in sim["summary"]])
    sim_mc = table(["", "Значение", "Примечание"], [tuple(e(c) for c in r) for r in mc])
    sim_st = table(["Предел и линия", "Отклик", "Звон"], [tuple(e(c) for c in r) for r in steps if "линия 300" in r[0]])
    legend = "".join(f'<span class="lg"><i class="p-{g}"></i>{e(n)} · {c}</span>' for (g, n), c in sorted(groups.items(), key=lambda x: -x[1]))

    sections = [
        ("instrument", "Прибор", f'''<p class="lead">MIRA — исследовательская платформа для мемристорных кроссбаров: чтение и программирование ячеек, формовка, умножение вектора на матрицу и спайковые модели. Прибор собран из плат KiCad 10, у каждой своя версия.</p>
<div class="split"><figure>{fig_layout()}<figcaption>Компоновка: карты стоят вертикально в слотах DDR4-288 квадратом вокруг сокета. Все 64 канала одинаковые, роли BL / WL / NL назначает плата Crossbar.</figcaption></figure>
<div class="boards">{board_cards}</div></div>''', "8.2 · 27.11–01.12"),
        ("spec", "Требования", f'''<p class="lead">{len(items)} пунктов ТЗ: <b>{counts["решено"]}</b> решено, <b>{counts["предв."]}</b> предварительно, <b>{counts["открыто"]}</b> открыто.</p>
<div class="legend"><span class="lg"><i class="s-done"></i>решено</span><span class="lg"><i class="s-pre"></i>предварительно</span><span class="lg"><i class="s-open"></i>открыто</span></div>
<div class="scroll">{fig_spec(secs, items)}</div><h3>Открытые пункты</h3>{spec_open}''', None),
        ("channel", "Канал и измерение", f'''<p class="lead">Один канал AFE: ЦАП задаёт напряжение линии, усилитель держит его через резистор предела, ток читает разностный усилитель. Номиналы взяты из схемы.</p>
<p class="lead"><a href="channel.html">Канал в движении →</a> диаграмма, схема KiCad и плата ячейки CH0, по которым бегут токи из моделирования: что входит в каждый блок и что выходит, на каждом проводе и дорожке.</p>
<div class="scroll">{fig_channel(cv)}</div>
<h3>Моделирование канала CH0</h3><p class="note">Отчёт {e(sim["date"])}, коммит <code>{e(sim["commit"])}</code>, ngspice по схеме KiCad.</p>
{sim_sum}<h3>Ступенька 1,00 → 1,25 В, линия 300 пФ</h3>{sim_st}<h3>Монте-Карло всех R и C канала</h3>{sim_mc}''', "8.3 · 30.11–03.12"),
        ("afe", "Карта AFE", f'''<p class="lead">Карта вставляется в слот DDR4 DIMM-288 как модуль памяти; сигналы свои. Линии каналов окружены землёй, напротив них на другой стороне — сплошная земля.</p>
<div class="legend">{legend}</div><div class="scroll">{fig_pinout(pins)}</div>
<p class="note">Наведите на контакт, чтобы увидеть сигнал. Распиновка предварительная: материнская плата делается под неё.</p>''', "8.4 · 06.12–14.12"),
        ("power", "Питание, защита, формовка", f'''<p class="lead">Мощность одной карты AFE: {e(ptot[0]) if ptot else "—"} Вт типично, {e(ptot[1]) if ptot else "—"} Вт максимум. Ниже — по шинам на карте (светлая полоса — максимум).</p>
<div class="scroll">{fig_power(prows)}</div>
<p class="note">Платы питания и формовки ещё не начаты: раздел заполнится по мере их разработки.</p>''', "8.5 · 18.12–25.12"),
        ("mainboard", "Материнская плата и сводка", '''<p class="lead">Слоты карт, трассы до сокета и разъём модуля Zynq. Плата начнётся после карт AFE, питания, Crossbar и формовки.</p>''', "8.6 · 30.12–31.12"),
    ]
    nav = "".join(f'<a href="#{sid}">{e(t)}</a>' for sid, t, _, _ in sections)
    body = "".join(
        f'<section id="{sid}"><header class="sh"><h2>{e(t)}</h2>'
        + (f'<span class="due">раздел атласа {e(due)}</span>' if due else "")
        + f"</header>{content}</section>" for sid, t, content, due in sections)
    page = TEMPLATE.replace("{{NAV}}", nav).replace("{{BODY}}", body).replace("{{COMMIT}}", e(commit)).replace("{{DATE}}", now)
    OUT.write_text(page, encoding="utf-8")
    print(f"{OUT.relative_to(ROOT)}: {len(page) // 1024} KB, commit {commit}")


TEMPLATE = '''<title>Атлас MIRA</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans+Condensed:wght@500;600&family=IBM+Plex+Sans:wght@400;500;600&display=swap">
<style>
/* Layout: engineering atlas — sticky section rail on wide screens, one column on phones; figures drawn from repo data. */
:root{
  --bg:#f3f5f4; --panel:#ffffff; --ink:#17201d; --muted:#5b6964; --rule:#d5dcd9;
  --mask:#1f5c4a;      /* solder-mask green: structure, links */
  --gold:#b07d16;      /* ENIG gold: accent, versions */
  --gnd:#c3cbc8; --pwr:#d9932b; --line:#c8402f; --lvds:#2f6fb8; --ctl:#7b55b0; --rsvd:#eef1f0;
  --ok:#2f7d4f; --pre:#d9a93a; --open:#c8402f;
  --f-text:"IBM Plex Sans",system-ui,"Segoe UI",sans-serif;
  --f-head:"IBM Plex Sans Condensed","IBM Plex Sans",system-ui,sans-serif;
  --f-mono:"IBM Plex Mono",ui-monospace,"SFMono-Regular",monospace;
}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){
  --bg:#101614; --panel:#161e1b; --ink:#e3ebe7; --muted:#93a39d; --rule:#2a3531;
  --mask:#5fbf9c; --gold:#e0b04a; --gnd:#3a4642; --pwr:#e0a043; --line:#ef6b57; --lvds:#5c9be0; --ctl:#a283d6; --rsvd:#1d2623;
  --ok:#4fb37a; --pre:#e0b04a; --open:#ef6b57; color-scheme:dark}}
:root[data-theme="dark"]{
  --bg:#101614; --panel:#161e1b; --ink:#e3ebe7; --muted:#93a39d; --rule:#2a3531;
  --mask:#5fbf9c; --gold:#e0b04a; --gnd:#3a4642; --pwr:#e0a043; --line:#ef6b57; --lvds:#5c9be0; --ctl:#a283d6; --rsvd:#1d2623;
  --ok:#4fb37a; --pre:#e0b04a; --open:#ef6b57; color-scheme:dark}
*{box-sizing:border-box}
body{background:var(--bg);color:var(--ink);font:15px/1.6 var(--f-text);margin:0}
a{color:var(--mask)}
code,.f-mono{font-family:var(--f-mono)}
.top{display:flex;align-items:center;justify-content:space-between;gap:12px;padding-block:18px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px));border-bottom:1px solid var(--rule);background:var(--panel)}
.brand{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap}
.brand h1{font:600 26px/1 var(--f-head);letter-spacing:.02em;margin:0}
.brand span{font:12px var(--f-mono);color:var(--muted)}
.theme{display:flex;border:1px solid var(--rule);border-radius:6px;overflow:hidden}
.theme button{font:12px var(--f-text);background:none;color:var(--muted);border:0;padding:6px 10px;cursor:pointer}
.theme button[aria-pressed="true"]{background:var(--mask);color:var(--panel)}
.theme button:focus-visible,.rail a:focus-visible{outline:2px solid var(--gold);outline-offset:2px}
.wrap{display:grid;grid-template-columns:220px minmax(0,1fr);gap:40px;max-width:1240px;margin:0 auto;padding-block:28px 64px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
.rail{position:sticky;top:calc(env(safe-area-inset-top,0px) + 20px);align-self:start;display:flex;flex-direction:column;gap:2px;border-left:2px solid var(--rule)}
.rail a{text-decoration:none;color:var(--muted);padding:6px 12px;margin-left:-2px;border-left:2px solid transparent;font-size:14px}
.rail a:hover,.rail a.on{color:var(--ink);border-left-color:var(--gold)}
main{display:flex;flex-direction:column;gap:56px;min-width:0}
section{scroll-margin-top:20px;min-width:0}
.sh{display:flex;align-items:baseline;justify-content:space-between;gap:12px;flex-wrap:wrap;border-bottom:1px solid var(--rule);padding-bottom:8px;margin-bottom:16px}
h2{font:600 24px/1.2 var(--f-head);margin:0;text-wrap:balance}
h3{font:600 17px/1.3 var(--f-head);margin:28px 0 10px;letter-spacing:.01em}
.due{font:12px var(--f-mono);color:var(--gold);letter-spacing:.04em}
.lead{max-width:68ch;margin:0 0 18px}
.note{color:var(--muted);font-size:13px;max-width:70ch}
.split{display:grid;grid-template-columns:minmax(0,360px) minmax(0,1fr);gap:28px;align-items:start}
figure{margin:0}
figcaption{font-size:13px;color:var(--muted);margin-top:8px}
.boards{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:12px}
.bcard{background:var(--panel);border:1px solid var(--rule);border-radius:6px;padding:14px 16px;display:flex;flex-direction:column;gap:4px}
.bcard h3{margin:0;font-size:16px}
.bcard p{margin:0;font-size:13px;color:var(--muted);flex:1}
.bver{font:500 20px var(--f-mono);color:var(--gold)}
.bmeta{font:12px var(--f-mono);color:var(--muted)}
.scroll{overflow-x:auto;max-width:100%}
.fig{width:100%;height:auto;max-width:100%;display:block}
.fig-wide{min-width:640px}
.f-board{fill:var(--panel);stroke:var(--rule)} .f-card{fill:var(--panel);stroke:var(--mask);stroke-width:1.2} .f-alt{stroke:var(--gold)}
.f-xbar{fill:var(--rsvd);stroke:var(--gold);stroke-width:1.2} .f-socket{fill:none;stroke:var(--gold);stroke-dasharray:3 2}
.f-lab{font:600 12px var(--f-head);fill:var(--ink);text-anchor:middle} .f-small{font-weight:400;fill:var(--muted)}
.f-cap{font:11px var(--f-text);fill:var(--muted)} .f-axis{font:12px var(--f-text);fill:var(--ink)} .f-tick{font:9px var(--f-mono);fill:var(--muted);text-anchor:middle}
.f-mono{font-size:11px;fill:var(--muted)} .f-wire{stroke:var(--muted);stroke-width:1.4;fill:none} .f-dash{stroke-dasharray:3 3} .f-arrow{fill:var(--muted)}
.s-done{fill:var(--ok)} .s-pre{fill:var(--pre)} .s-open{fill:var(--open)}
.p-gnd{fill:var(--gnd)} .p-pwr{fill:var(--pwr)} .p-line{fill:var(--line)} .p-lvds{fill:var(--lvds)} .p-ctl{fill:var(--ctl)} .p-rsvd{fill:var(--rsvd);stroke:var(--rule)}
.b-max{fill:var(--pwr);opacity:.3} .b-typ{fill:var(--pwr)}
.legend{display:flex;flex-wrap:wrap;gap:6px 16px;margin:0 0 10px;font-size:13px;color:var(--muted)}
.lg{display:inline-flex;align-items:center;gap:6px}
.lg i{width:12px;height:12px;border-radius:2px;display:inline-block}
.lg i.s-done{background:var(--ok)} .lg i.s-pre{background:var(--pre)} .lg i.s-open{background:var(--open)}
.lg i.p-gnd{background:var(--gnd)} .lg i.p-pwr{background:var(--pwr)} .lg i.p-line{background:var(--line)} .lg i.p-lvds{background:var(--lvds)} .lg i.p-ctl{background:var(--ctl)} .lg i.p-rsvd{background:var(--rsvd);border:1px solid var(--rule)}
.tbl{overflow-x:auto;border:1px solid var(--rule);border-radius:6px;background:var(--panel)}
table{border-collapse:collapse;width:100%;font-size:13.5px}
th,td{text-align:left;padding:8px 12px;border-bottom:1px solid var(--rule);vertical-align:top}
th{font:600 12px var(--f-text);color:var(--muted);letter-spacing:.04em;text-transform:uppercase}
tr:last-child td{border-bottom:0}
td{font-variant-numeric:tabular-nums}
.pill{font:500 12px var(--f-text);padding:2px 8px;border-radius:99px;white-space:nowrap}
.pill.ok{color:var(--ok);border:1px solid var(--ok)} .pill.bad{color:var(--open);border:1px solid var(--open)}
footer{color:var(--muted);font:12px var(--f-mono);border-top:1px solid var(--rule);padding-top:12px}
@media (max-width:860px){.wrap{grid-template-columns:minmax(0,1fr);gap:20px}.rail{position:static;flex-direction:row;flex-wrap:wrap;border-left:0;gap:4px}.rail a{border:1px solid var(--rule);border-radius:99px;margin:0;padding:4px 10px;font-size:13px}.split{grid-template-columns:minmax(0,1fr)}}
@media (prefers-reduced-motion:no-preference){html{scroll-behavior:smooth}}
</style>
<div class="top"><div class="brand"><h1>Атлас MIRA</h1><span>сборка {{DATE}} · коммит {{COMMIT}}</span></div>
<div class="theme" role="group" aria-label="Тема"><button id="t-system" data-t="system">авто</button><button id="t-light" data-t="light">светлая</button><button id="t-dark" data-t="dark">тёмная</button></div></div>
<div class="wrap"><nav class="rail" aria-label="Разделы">{{NAV}}</nav>
<main>{{BODY}}<footer>Собрано из репозитория скриптом docs/atlas/build.py: ТЗ, версии плат, распиновка слота, схема канала, отчёт моделирования, бюджет мощности.</footer></main></div>
<script>
(function(){
  var root=document.documentElement, btns=document.querySelectorAll('.theme button');
  function set(t){ if(t==='system'){root.removeAttribute('data-theme')} else {root.setAttribute('data-theme',t)}
    btns.forEach(function(b){b.setAttribute('aria-pressed',String(b.dataset.t===t))});
    try{localStorage.setItem('mira-atlas-theme',t)}catch(e){} }
  var saved='system'; try{saved=localStorage.getItem('mira-atlas-theme')||'system'}catch(e){}
  set(saved); btns.forEach(function(b){b.addEventListener('click',function(){set(b.dataset.t)})});
  var links=document.querySelectorAll('.rail a');
  if('IntersectionObserver' in window){
    var io=new IntersectionObserver(function(es){es.forEach(function(en){ if(en.isIntersecting){
      links.forEach(function(a){a.classList.toggle('on',a.getAttribute('href')==='#'+en.target.id)})}})},{rootMargin:'-20% 0px -70% 0px'});
    document.querySelectorAll('main section').forEach(function(s){io.observe(s)});
  }
})();
</script>
'''

if __name__ == "__main__":
    build()
