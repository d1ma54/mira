"""Figures of the AFE page that are not schematics: block diagram, card edge, power tree, bus timing, layers (SVG), charts (HTML rows)."""
import json
import math
from html import escape
from pathlib import Path

from sch import figure

BOARD = json.loads(Path(__file__).with_name("board.json").read_text())


class G:
    def __init__(self, name, w, h, label):
        self.name, self.w, self.h, self.label, self.o, self.over = name, w, h, label, [], []

    def a(self, s):
        self.o.append(s)

    def t(self, x, y, s, c="", a=""):
        an = {"": "", "m": ' text-anchor="middle"', "e": ' text-anchor="end"'}[a]
        self.a(f'<text x="{x:g}" y="{y:g}"{an}' + (f' class="{c}"' if c else "") + f">{escape(str(s))}</text>")

    def r(self, x, y, w, h, c="b", rx=0, title=""):
        self.a(f'<rect class="{c}" x="{x:.4g}" y="{y:.4g}" width="{w:.4g}" height="{h:.4g}"' + (f' rx="{rx}"' if rx else "") + (f"><title>{escape(title)}</title></rect>" if title else "/>"))

    def l(self, d, c="w", arrow=False):
        self.a(f'<path class="{c}" d="{d}"' + (f' marker-end="url(#ar-{self.name}{"h" if "hot" in c else ""})"' if arrow else "") + "/>")

    def hit(self, d, net="", part="", area=False):
        """invisible area that opens the viewer on a net or on a part"""
        self.over.append(f'<path class="hit{" z" if area else ""}" data-{"see" if net else "part"}="{escape(net or part)}" d="{d}"/>')

    def box(self, x, y, w, h, title, *sub, c="b"):
        self.r(x, y, w, h, c)
        n = len(sub)
        y0 = y + h / 2 + 5 - n * 8
        self.t(x + w / 2, y0, title, "r", "m")
        for i, s in enumerate(sub):
            self.t(x + w / 2, y0 + 17 * (i + 1), s, "v", "m")

    def svg(self, cap):
        m = "".join(f'<marker id="ar-{self.name}{k}" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path class="{c}" d="M0 0 8 4 0 8z"/></marker>' for k, c in (("", "j"), ("h", "ah")))
        print(f"{self.name}: drawn")
        return figure(self.name, self.o, self.label, cap, f"<defs>{m}</defs>", self.over)


def block():
    g = G("block", 1190, 500, "Блок-схема карты: команда от Zynq идёт через ПЛИС, ЦАП и усилитель на линию кроссбара, ток возвращается через два вида АЦП обратно в ПЛИС и Zynq")
    g.box(10, 130, 96, 190, "Zynq", "вне карты", c="b out"); g.box(1086, 60, 104, 296, "Кроссбар", "вне карты", c="b out")
    g.box(190, 60, 124, 296, "ПЛИС", "управляет", "и собирает", "данные")
    g.box(386, 60, 152, 74, "16 ЦАП", "14 бит, 10 млн/с"); g.box(602, 60, 164, 74, "16 усилителей", "держат напряжение"); g.box(832, 60, 176, 74, "Пределы и ключи", "4 предела", )
    g.box(386, 160, 152, 58, "16 регистров", "положение ключей")
    g.box(832, 250, 176, 74, "Измерение тока", "разность OUT − F"); g.box(602, 216, 164, 60, "2 точных АЦП", "16 бит, 800 тыс./с"); g.box(602, 296, 164, 60, "2 быстрых АЦП", "12 бит, 20–40 млн/с")
    g.box(190, 404, 818, 62, "Питание карты", "±15 В для каналов · 3,3 В для ЦАП · 2,8 В и 1,8 В для осциллографа · 2,5 В и 1,1 В для ПЛИС")
    for d, h in (("M106 180H182", 1), ("M314 97H378", 1), ("M538 97H594", 1), ("M766 97H824", 1), ("M1008 97H1078", 1), ("M314 189H378", 0), ("M538 189H890V142", 0)):
        g.l(d, "w hot" if h else "w", True)
    g.l("M950 134V242", "w hot", True); g.l("M832 266H774", "w hot", True); g.l("M832 312H774", "w hot", True)
    g.l("M602 246H322", "w hot", True); g.l("M602 326H322", "w hot", True); g.l("M190 280H114", "w hot", True)
    g.l("M118 435H182", "w", True); g.t(10, 430, "±18, +5, +3,3 В", "r"); g.t(10, 448, "со слота", "v")
    g.t(112, 168, "команда", "v"); g.t(112, 300, "данные", "v"); g.t(322, 84, "код", "v"); g.t(322, 180, "биты", "v"); g.t(772, 84, "VSET", "v"); g.t(1012, 84, "LINE0–15", "v")
    g.t(958, 186, "напряжение", "v"); g.t(958, 203, "на резисторе", "v"); g.t(420, 238, "точный ток", "v"); g.t(420, 345, "форма тока", "v")
    return g


def slot():
    P = BOARD["pads"]; k = 8.0; x0 = 46
    g = G("slot", 1160, 276, "Край карты: 288 контактов в два ряда, красным показаны 16 линий, чёрным питание, полосой пары LVDS")
    def kind(n):
        n = n.split("/")[-1]
        if n.startswith("LINE"): return "fr", n[4:]
        if n.startswith("Net-(FB10") : return "f2", ""
        if n[:2] in ("TX", "RX") or n.startswith(("TRIG", "LINK_CLK")): return "f3", ""
        if n.startswith("unconnected"): return "f0", ""
        if n in ("GND",): return "f1", ""
        return "f4", ""
    rows = (("Спереди, контакты 1–144", 92, [p for p in P if p["n"] <= 144]), ("Сзади, контакты 145–288", 158, [p for p in P if p["n"] > 144]))
    g.r(x0, 40, BOARD["w"] * k, 188, "card")
    for name, y, ps in rows:
        for p in ps:
            c, num = kind(p["net"]); x = x0 + p["x"] * k
            g.r(x - 2.4, y, 4.8, 40, c, title=f"контакт {p['n']}: {p['net'].split('/')[-1] if not p['net'].startswith(('unconnected', 'Net-')) else ('резерв' if p['net'].startswith('unconnected') else 'питание')}")
            if num:
                g.t(x, y - 7 if y < 120 else y + 55, num, "r", "m")
    def span(ns): xs = [p["x"] for p in P if p["n"] in ns]; return x0 + min(xs) * k, x0 + max(xs) * k
    def br(ns, y, s, up=True):
        a, b = span(ns); d = -6 if up else 6
        g.l(f"M{a - 3:.1f} {y}v{d}H{b + 3:.1f}v{-d}"); g.t((a + b) / 2, y + (d - 8 if up else d + 16), s, "v", "m")
    lv = [p["n"] for p in P if kind(p["net"])[0] == "f3"]
    br([n for n in lv if n <= 144], 82, "пары LVDS"); br(range(122, 135), 82, "питание")
    br([n for n in lv if 144 < n < 243], 234, "пары LVDS", False); br((247, 259), 234, "LVDS, такт, служебные", False); br((266, 278), 234, "питание", False); br((214, 216), 234, "защита", False)
    g.t(x0, 26, "Спереди: линии 8–15", "r"); g.t(x0, 256, "Сзади: линии 0–7", "r")
    return g


RAILS = (("+18 В", "LM317M", "U106", "+15 В", "64 OPA197, ключи, ток линий", 1.13, 2.57, 15), ("−18 В", "LM337", "U107", "−15 В", "то же", 1.13, 2.57, 15),
         ("+5 В", "AMS1117", "U105", "+3,3 В ан.", "16 ЦАП", .63, .79, 3.3), ("+5 В", "FB301, FB302", "", "AVCC 5 В", "2 точных АЦП", .43, .47, 5),
         ("+5 В", "TLV62569", "U102", "+1,8 В", "2 АЦП осциллографа", 1.00, 1.15, 1.8), ("+5 В", "TLV62569", "U101", "+1,1 В", "ядро ПЛИС", .17, .39, 1.1),
         ("+3,3 В", "ME6211C28", "U104", "+2,8 В", "18 TPH2502 осциллографа", .66, .76, 2.8), ("+3,3 В", "ME6211C25", "U103", "+2,5 В", "ПЛИС: VCCAUX и LVDS", .15, .28, 2.5),
         ("+3,3 В", "напрямую", "", "+3,3 В", "ПЛИС, регистры, флеш", .12, .30, 3.3))


def tree():
    g = G("tree", 1160, 462, "Дерево питания: четыре напряжения со слота превращаются в девять шин, справа мощность каждой шины")
    g.t(12, 22, "Со слота", "v"); g.t(170, 22, "Чем получаем", "v"); g.t(400, 22, "Шина", "v"); g.t(520, 22, "Кто потребляет", "v"); g.t(760, 22, "Мощность: типовая и наибольшая", "v")
    y0, h = 36, 46; groups = {}
    for i, (vin, part, ref, rail, who, a, b, v) in enumerate(RAILS):
        y = y0 + i * h; groups.setdefault(vin, []).append(y + 20)
        g.l(f"M120 {y + 20}H162", "w", True); g.r(166, y + 3, 170, 34); g.t(251, y + 25, f"{ref} {part}".strip(), "", "m")
        g.l(f"M336 {y + 20}H392", "w", True); g.t(400, y + 25, rail, "r"); g.t(520, y + 25, who)
        pa, pb = a, b; k = 105
        g.r(760, y + 9, pb * k, 22, "f1", title=f"{rail}: до {b * 1000 / v:.0f} мА"); g.r(760, y + 9, pa * k, 22, "f2", title=f"{rail}: около {a * 1000 / v:.0f} мА")
        g.t(768 + pb * k, y + 25, f"{pa:.2f} / {pb:.2f} Вт".replace(".", ","), "v")
    for vin, ys in groups.items():
        g.l(f"M120 {ys[0]}V{ys[-1]}"); m = (ys[0] + ys[-1]) / 2; g.l(f"M84 {m}H120"); g.t(12, m + 5, vin, "r")
    return g


def bus():
    g = G("bus", 1160, 330, "Шина ЦАП: ПЛИС через резисторы 36 Ом кормит середину линии с восемью ЦАП; ниже такты записи за 100 нс")
    g.box(20, 66, 110, 64, "ПЛИС", "выход ≈50 Ом"); g.l("M130 98H186", "w hot"); g.r(186, 90, 44, 16, "b hot"); g.t(208, 80, "36 Ом", "r", "m"); g.l("M230 98H700", "w hot")
    g.t(330, 90, "14 линий кода на одну шину", "v")
    xs = [330 + 106 * i for i in range(8)]
    g.l("M700 98V140", "w hot"); g.l(f"M{xs[0]} 140H{xs[-1]}", "w hot")
    for x, c in zip(xs, (0, 8, 1, 9, 2, 10, 3, 11)):
        g.l(f"M{x} 140V158", "w hot"); g.r(x - 40, 158, 80, 34); g.t(x, 180, f"ЦАП {c}", "r", "m")
    g.a('<circle class="j" cx="700" cy="140" r="3"/>'); g.t(712, 118, "середина: два плеча по 56 мм", "v")
    g.t(20, 238, "Код на шине", "r"); g.t(20, 290, "Такты CLOCK", "r")
    x0, w = 186, 116
    for i, c in enumerate((0, 8, 1, 9, 2, 10, 3, 11)):
        x = x0 + i * w; g.a(f'<path class="b" d="M{x} 233l8 -15h{w - 16}l8 15 -8 15h-{w - 16}z"/>'); g.t(x + w / 2, 238, f"код {c}", "", "m")
        xe = x + w / 2; g.l(f"M{x} 296H{xe}V270H{x + w * .85}V296H{x + w}", "w"); g.l(f"M{xe} 292V276", "k hot"); 
        g.t(x, 318, f"{i * 12.5:g}".replace(".", ","), "v", "m")
    g.t(x0 + 8 * w, 318, "100 нс", "v", "m")
    return g


def chain():
    g = G("chain", 1160, 190, "Две цепочки по восемь регистров: данные входят в первый и выходят из последнего")
    for y, nm, clr, L in ((44, "Левая цепочка", "SRL_SER", (3, 2, 1, 0, 8, 9, 10, 11)), (136, "Правая цепочка", "SRR_SER", (12, 13, 14, 15, 7, 6, 5, 4))):
        g.t(12, y - 22, nm, "r"); g.t(12, y + 5, clr, "v"); g.l(f"M84 {y}H124", "w hot", True)
        for i, c in enumerate(L):
            x = 128 + i * 128; g.r(x, y - 18, 100, 36); g.t(x + 50, y + 5, f"U{220 + c}: CH{c}", "", "m")
            if i < 7:
                g.l(f"M{x + 100} {y}H{x + 124}", "w", True)
    return g


def states():
    g = G("states", 1160, 250, "Четыре состояния линии: сигнал, земля, отключена, разряд — положение трёх ключей в каждом")
    S = (("Сигнал", "CONN 1 · BLEED 0", 1, 0, "VSET", "линия держит заданное", "напряжение, ток измеряется"), ("Земля", "CONN 1 · BLEED 0", 1, 0, "0 В", "то же самое, но код ЦАП", "соответствует нулю"),
         ("Отключена (Hi-Z)", "CONN 0 · BLEED 0", 0, 0, "ждёт", "линия висит в воздухе,", "предел ставим 5 нА"), ("Разряд", "CONN 0 · BLEED 1", 0, 1, "ждёт", "заряд линии уходит", "в землю через 1 кОм"))
    for i, (nm, bits, conn, bl, v, a, b) in enumerate(S):
        x = 14 + i * 290; h = " hot" if conn else ""; hb = " hot" if bl else ""
        g.t(x, 22, nm, "r"); g.t(x, 41, bits, "v")
        g.a(f'<path class="b{h}" d="M{x + 4} 70v60l50 -30z"/>'); g.t(x + 6, 152, v, "v")
        g.l(f"M{x + 54} 100H{x + 92}", "w" + h); g.l(f"M{x + 92} 100" + (f"H{x + 120}" if conn else "l25 -14"), "k" + h); g.l(f"M{x + 120} 100H{x + 222}", "w" + h)
        g.a(f'<circle class="dotc" cx="{x + 92}" cy="100" r="3"/><circle class="dotc" cx="{x + 120}" cy="100" r="3"/>'); g.t(x + 106, 80, "CONN", "v", "m")
        g.l(f"M{x + 160} 100V112", "w" + hb); g.r(x + 154, 112, 12, 30, "b" + hb); g.l(f"M{x + 160} 142V156", "w" + hb); g.l(f"M{x + 160} 180" + ("V156" if bl else "l-14 -22"), "k" + hb); g.l(f"M{x + 160} 180V190", "w" + hb)
        g.a(f'<circle class="dotc" cx="{x + 160}" cy="156" r="3"/><circle class="dotc" cx="{x + 160}" cy="180" r="3"/>'); g.l(f"M{x + 149} 190h22M{x + 153} 195h14M{x + 157} 200h6", "k"); g.t(x + 174, 132, "1 кОм", "v"); g.t(x + 174, 172, "BLEED", "v")
        if bl:
            g.l(f"M{x + 160} 100H{x + 222}", "w hot")
        g.a(f'<circle class="port{" hot" if conn or bl else ""}" cx="{x + 222}" cy="100" r="3.4"/>'); g.t(x + 196, 88, "LINE", "r")
        g.t(x, 224, a, ""); g.t(x, 242, b, "")
    return g


def si2(v, unit="с"):
    return si(float(f"{v:.2g}"), unit)


def si(v, unit="А"):
    for f, p in ((1, ""), (1e-3, "м"), (1e-6, "мк"), (1e-9, "н"), (1e-12, "п"), (1e-15, "ф")):
        if v >= f * .9995:
            x = v / f
            return (f"{x:.0f}" if x >= 99.5 else f"{x:.3g}").replace(".", ",") + " " + p + unit
    return "0"


def logrows(name, lo, hi, ticks, groups, label, cap):
    """groups: (title, [(css class, start or None, end, text)]). Bars on a log scale from 10^lo to 10^hi; the text stands where there is room."""
    p = lambda v: (math.log10(v) - lo) / (hi - lo) * 100
    o = []
    for title, rows in groups:
        o.append(f'<b>{escape(title)}</b><div>')
        for c, a, b, text in rows:
            x0, x1 = (p(a) if a else 0), p(b)
            tx = f"<span><em>{escape(text)}</em></span>"
            o.append(f'<p style="--a:{x0:.1f}%;--b:{x1 - x0:.1f}%"' + (' class="lt">' + tx + f'<i class="{c}"></i>' if x0 > 38 else f'><i class="{c}"></i>{tx}') + "</p>")
        o.append("</div>")
    ax = "".join(f'<span style="left:{p(v):.1f}%">{s}</span>' for v, s in ticks)
    print(f"{name}: drawn")
    return (f'<figure id="fig-{name}" class="log" style="--g:{100 / (hi - lo):.3f}%"><div class="rows" role="img" aria-label="{escape(label, quote=True)}">{"".join(o)}<b></b><div class="ax">{ax}</div></div><figcaption>{cap}</figcaption></figure>')


def ranges(c, cap):
    g = []
    for fs, (n, r) in zip((5e-3, 50e-6, 500e-9, 5e-9), c["ranges"].items()):
        a, b = r["scope_step_A"], r["adc_step_A"]
        g.append(("Предел " + n, [("f2", a, fs, f"осциллограф, от {si(a)}"), ("fr", b, fs, f"точный АЦП, от {si(b)}")]))
    return logrows("ranges", -13, -2, [(1e-12, "1 пА"), (1e-9, "1 нА"), (1e-6, "1 мкА"), (1e-3, "1 мА")], g, "Что видит каждый предел: от одной ступеньки АЦП до полной шкалы", cap)


def wait(c, cap):
    g = []
    for t1, (n, r) in zip((.57e-6, 1.02e-6, .86e-6, 428.79e-6), c["ranges"].items()):
        t2, t3 = 5 * r["tau_s"], 9.2 * r["tau_s"] + r["ta"]
        g.append(("Предел " + n, [("f4", None, t1, f"линия: {si2(t1)}"), ("f2", None, t2, f"осциллограф: {si2(t2)}"), ("fr", None, t3, f"точный АЦП: {si2(t3)}")]))
    return logrows("wait", -7, -2, [(1e-7, "0,1 мкс"), (1e-6, "1 мкс"), (1e-5, "10 мкс"), (1e-4, "0,1 мс"), (1e-3, "1 мс")], g, "Сколько ждать после ступеньки: линия, ток на осциллографе и точный АЦП для каждого предела", cap)


LAYERS = {"F.Cu": ("F", "детали лицевой стороны, каналы 8–15, короткие связи"), "In1.Cu": ("In1", "сигналы каналов лицевой стороны"), "In2.Cu": ("In2", "сплошная земля"), "In3.Cu": ("In3", "питание"),
          "In4.Cu": ("In4", "пересечения: шины и управление"), "In5.Cu": ("In5", "сплошная земля"), "In6.Cu": ("In6", "сигналы каналов обратной стороны"), "B.Cu": ("B", "детали обратной стороны, каналы 0–7, короткие связи")}


def stack():
    L = [s for s in BOARD["stack"] if s["type"] in ("copper", "prepreg", "core")]
    g = G("stack", 1160, 300, "Восемь медных слоёв карты и толщина изоляции между ними")
    y = 16
    for s in L:
        if s["type"] == "copper":
            nm, what = LAYERS[s["name"]]; gnd = "земля" in what
            g.r(150, y, 420, 12, "f2" if gnd else "fr" if "сигнал" in what else "f4", title=f"{nm}: медь {s['mm']:g} мм"); g.t(138, y + 11, nm, "r", "e"); g.t(590, y + 11, what)
            y += 12
        else:
            h = 14 + s["mm"] * 60; g.r(150, y, 420, h, "f1"); g.t(360, y + h / 2 + 5, f"{s['mm']:g} мм".replace(".", ","), "v", "m"); y += h
    return g
