"""The map of the card: blocks, and between them the arrows with the number of wires. Every arrow is counted from the netlist (see `build`)."""
import collections
import re
from html import escape

# id: (lines of the title, what it is, parts of channel 0 / of half A / other parts, section, column, row, rows high)
BLOCKS = {
 "slot": (("Слот",), "Край карты с 288 контактами. Отсюда приходят питание, такт, старт и команды, сюда уходят данные.", "J101", "io", 0, 0, 3),
 "eep": (("Память", "калибровки"), "Микросхема U219 помнит серийный номер и поправки именно этой карты.", "U219 R232-R236 C259", "fpga", 0, 3, 1),
 "fpga": (("ПЛИС", "U201"), "Мозг карты: принимает команды, раздаёт коды шестнадцати ЦАП, управляет ключами, собирает числа четырёх АЦП.", "U201 C201-C232 FB201 R201-R204 RN201-RN212", "fpga", 1, 0, 4),
 "dac": (("16 ЦАП",), "Превращают код в два тока, IA и IB. По одному ЦАП на канал.", "U701 R701-R703 C701-C703 C722 C723", "dac", 2, 0, 1),
 "reg": (("16 регистров",), "По регистру на канал. Помнят, какие ключи замкнуты.", "U220-U235 R231 R237 R240-R287 C260-C275", "regs", 3, 1, 1),
 "sadc": (("2 АЦП", "осциллографа"), "Записывают форму тока: 12 бит, 20–40 млн раз в секунду на каждом канале.", "U401 FB401 FB402 C460-C470 C480 C481 C490 C491 C493 R480-R492", "scope", 2, 2, 1),
 "prec": (("2 точных", "АЦП"), "Медленно и точно: 16 бит, до 800 тысяч раз в секунду.", "U301 U302 R301-R318 FB301 FB302 C301-C331", "precise", 2, 3, 1),
 "sub": (("Разность", "IA − IB"), "Усилитель U702 вычитает один ток из другого. Получается VSET: сколько вольт нужно на линии.", "U702 R704-R707 C704 C709 C710", "dac", 3, 0, 1),
 "rng": (("Пределы", "тока"), "Четыре резистора и ключи U704. Через выбранный резистор идёт весь ток линии.", "U704 R708-R711 R719 C705-C707 C714 C724", "amp", 3, 1, 1),
 "sin": (("Вход", "осциллографа"), "Ослабляет сигнал в 12,1 раза и делает из одного провода два.", "U402-U410 R410-R457 R494-R498 C410-C433 C495-C498 D410-D425", "scope", 3, 2, 1),
 "amp": (("Усилитель", "канала"), "U703 держит на линии ровно столько, сколько просит VSET.", "U703 C711 C712", "amp", 4, 0, 1),
 "sw": (("Ключи", "линии"), "U705 подключает канал к линии, возвращает её напряжение и разряжает её.", "U705 R712 C725 R713 C715 C716", "line", 4, 1, 1),
 "cur": (("Измерение", "тока"), "U706 и U707 снимают напряжение с резистора предела. Это и есть ток линии.", "U706 U707 R714-R718 C708 C717-C720", "cur-m", 4, 2, 1),
 "line": (("16 линий", "к кроссбару"), "Тоже контакты слота. По ним карта держит напряжение на ячейках.", "", "line", 4, 3, 1),
 "flash": (("Флеш",), "Хранит прошивку ПЛИС, пока питания нет.", "U202 R205-R210 R220 C240", "fpga", 0, 4, 1),
 "osc": (("Генератор", "25 МГц"), "Свой такт для медленной логики.", "Y201 R221 C241", "fpga", 1, 4, 1),
 "jtag": (("Программатор",), "Разъём JTAG: первая запись прошивки и отладка.", "J201 R211-R214", "fpga", 2, 4, 1),
 "led": (("Светодиоды",), "Два огонька: видно, что ПЛИС загрузилась.", "D201 D202 R222 R223", "fpga", 3, 4, 1),
 "filt": (("Фильтры", "четырёх шин"), "Бусины, диоды и конденсаторы на входе. Не пускают на карту помехи и защищают от перекоса шин.", "FB101-FB104 D101-D104 C101-C108", "power", 0, 5, 1),
 "pm15": (("±15 В",), "Два линейных стабилизатора для всех усилителей и ключей каналов.", "U106 U107 R120-R123 R130-R133 C150-C155 C160-C165 D105 D106", "power", 1, 5, 1),
 "buck": (("1,1 и 1,8 В",), "Два преобразователя с дросселями: для ядра ПЛИС и для АЦП осциллографа.", "U101 U102 L101 L102 R110-R115 C120-C127", "power", 2, 5, 1),
 "ldo": (("2,5 · 2,8 · 3,3 В",), "Три тихих стабилизатора: для быстрых пар, для усилителей осциллографа и для ЦАП.", "U103-U105 C130-C135 C140-C142", "power", 3, 5, 1),
}
CW, CH, PX, PY = 128, 58, 172, 92                                     # block size and pitch
TOP = 16
c = lambda k: BLOCKS[k][4] * PX
r = lambda k, n=0: TOP + (BLOCKS[k][5] + n) * PY
# from, to, path, 1 = the way of the signal, what goes there, step of a walk
LINKS = [
 ("slot", "fpga", "R 29", 1, "Такт LINK_CLK, старт TRIG, команды RX0 и RX1, разрешение ARM_OK, перезапуск, номер слота и I2C.", ("out", 3)),
 ("fpga", "slot", "L 213", 1, "Восемь пар с данными TX0…TX7 и линия отказа FAULT_N.", ("out", 6)),
 ("slot", "eep", "D 64", 0, "Номер слота и I2C. По ним Zynq читает калибровку карты.", ("fpga", 16)),
 ("fpga", "dac", "R 29", 1, "Две шины кода по 14 проводов и 16 тактов. На каждом проводе стоит резистор 36 Ом.", ("dac", 2)),
 ("fpga", "reg", "R 121", 0, "По четыре провода на каждую из двух цепочек: данные, сдвиг, защёлка, сброс.", ("regs", 1)),
 ("sadc", "fpga", "L 199", 1, "Восемь пар данных с каждого АЦП, такт битов DCO и начало слова FCO.", ("scope", 17)),
 ("fpga", "sadc", "R 229", 0, "Такт выборки и настройка: SCLK и SDIO.", ("scope", 13)),
 ("prec", "fpga", "L 291", 1, "Готовые числа SDOA и SDOB и сигнал «занят».", ("precise", 10)),
 ("fpga", "prec", "R 321", 0, "Команда измерить, выбор, такт чтения и настройка.", ("precise", 7)),
 ("dac", "sub", "R 29", 1, "Токи IA и IB каждого канала.", ("dac", 8)),
 ("sub", "amp", "R 29", 1, "VSET: сколько вольт нужно на линии.", ("dac", 13)),
 ("amp", "rng", "P M{x4+30} {y0+58}V{y0+75}H{x3+98}V{y1} {x4-22} {y0+71}", 1, "OUT: выход усилителя. Через него идёт весь ток линии.", ("amp", 3)),
 ("rng", "sw", "R 121", 1, "Узел F: ток уже прошёл через резистор предела.", ("amp", 9)),
 ("sw", "amp", "U 92", 0, "SENSE: настоящее напряжение линии.", ("line", 3)),
 ("sw", "line", "P M{x4+128} {y1+29}H{x4+148}V{y3+29}H{x4+128} {x4+159} {y2+76}", 1, "LINE0…LINE15: линии к кроссбару.", ("line", 2)),
 ("rng", "cur", "P M{x3+80} {y1+58}V{y1+81}H{x4+80}V{y2} {x4+56} {y1+77}", 1, "Напряжение после резистора предела, узел F.", ("cur-m", 2)),
 ("amp", "cur", "P M{x4+128} {y0+29}H{x4+138}V{y2+29}H{x4+128} {x4+149} {y0+80}", 1, "Напряжение до резистора предела, OUT.", ("cur-m", 1)),
 ("cur", "sin", "L 213", 1, "I_FAST: ток в виде напряжения, без фильтра.", ("scope", 1)),
 ("sin", "sadc", "L 199", 1, "Два провода на канал: один вверх, другой вниз.", ("scope", 6)),
 ("sadc", "sin", "R 229", 0, "Середина шкалы, 0,9 В. От неё отсчитывают все восемь усилителей.", ("scope", 8)),
 ("cur", "prec", "P M{x4+36} {y2+58}V{y2+75}H{x2+90}V{y3} {x3+64} {y2+71}", 1, "I_SLOW: тот же ток, но без быстрого шума.", ("precise", 1)),
 ("reg", "rng", "R 121", 0, "RNG1…RNG3: какой предел включить.", ("regs", 7)),
 ("reg", "sw", "P M{x2+104} {y1+58}V{y1+69}H{x4+26}V{y1+58} {x3-20} {y1+65}", 0, "CONN подключает линию, BLEED её разряжает.", ("regs", 8)),
 ("reg", "sadc", "D 40", 0, "Выбор, сон и синхронизация АЦП. Это свободные биты регистров.", ("regs", 13)),
 ("reg", "prec", "P M{x2} {y1+44}H{x2-9}V{y3+8}H{x2} {x2-17} {y1+79}", 0, "Сброс точных АЦП, тоже свободные биты.", ("regs", 11)),
 ("fpga", "flash", "P M{x1+16} {y3+58}V{y3+70}H{x0+64}V{y4} {x0+53} {y4-5}", 0, "Выбор, такт и команда чтения.", ("fpga", 5)),
 ("flash", "fpga", "P M{x0+100} {y4}V{y4-11}H{x1+38}V{y3+58} {x1+27} {y4-14}", 0, "Биты прошивки.", ("fpga", 7)),
 ("osc", "fpga", "U 64", 0, "Меандр 25 МГц.", ("fpga", 12)),
 ("jtag", "fpga", "P M{x2+30} {y4}V{y4-10}H{x1+88}V{y3+58} {x1+97} {y4-13}", 0, "Команды программатора: TCK, TMS, TDI.", ("fpga", 9)),
 ("fpga", "jtag", "P M{x1+106} {y3+58}V{y3+74}H{x2+80}V{y4} {x2+91} {y4-4}", 0, "Ответ ПЛИС, TDO.", ("fpga", 10)),
 ("fpga", "led", "P M{x1+120} {y3+58}V{y3+66}H{x3+64}V{y4} {x3+75} {y4-8}", 0, "Два провода, через резисторы 1 кОм.", ("fpga", 13)),
]
SUPPLY = [("slot", "filt", "P M{x0} {y2+29}H{x0-14}V{y5+29}H{x0} 0 0", ("power", 0)), ("filt", "pm15", "R 489", ("power", 1)),
          ("filt", "buck", "P M{x0+96} {y5}V{y5-14}H{x2+64}V{y5} 0 0", ("power", 7)), ("filt", "ldo", "P M{x0+96} {y5}V{y5-14}H{x3+64}V{y5} 0 0", ("power", 7))]


def owner(ref, pin, pinname):
    if ref == "J101" and "LINE" in pinname:
        return "line"
    p, k = re.fullmatch(r"([A-Z]+)(\d+)", ref).groups(); k = int(k); k = 700 + k % 100 if k >= 700 else k - 100 if 500 <= k < 600 else k
    return INDEX[p, k]


INDEX = {}
for _b, _v in BLOCKS.items():
    for _q in _v[2].split():
        _m = re.fullmatch(r"([A-Z]+)(\d+)(?:-[A-Z]+(\d+))?", _q)
        for _i in range(int(_m[2]), int(_m[3] or _m[2]) + 1):
            assert (_m[1], _i) not in INDEX, _q; INDEX[_m[1], _i] = _b


def path(a, b, spec):
    """'R 18': straight to the right at y = 18 below the top of the drawing; 'D 52': down, 52 from the left edge; 'P path x y': as given"""
    kind, rest = spec.split(" ", 1); v = {f"x{i}": i * PX for i in range(5)} | {f"y{i}": TOP + i * PY for i in range(6)}
    if kind == "P":
        q = re.sub(r"\{([^}]+)\}", lambda m: f"{eval(m[1], {}, v):g}", rest).rsplit(" ", 2); return q[0], float(q[1]), float(q[2])
    d = float(rest)
    if kind in "RL":
        y = TOP + d; x0, x1 = (c(a) + CW, c(b)) if kind == "R" else (c(a), c(b) + CW); return f"M{x0:g} {y:g}H{x1:g}", (x0 + x1) / 2 - 4, y - 6
    x = c(a) + d; y0, y1 = (r(a, BLOCKS[a][6] - 1) + CH, r(b)) if kind == "D" else (r(a), r(b, BLOCKS[b][6] - 1) + CH); return f"M{x:g} {y0:g}V{y1:g}", x + 11, (y0 + y1) / 2 + 5


def build(nets, src, recv, supply):
    """counts the wires between the blocks and compares them with the arrows; returns the figure and the data for the page"""
    name = {(a, b): f for q in nets.values() for a, b, f in q}; got = collections.defaultdict(list)
    for n, s in src.items():
        if n == "GND":
            continue
        A = {owner(a, b, name[a, b]) for a, b in s}; B = {owner(a, b, name[a, b]) for a, b in recv[n]}
        for a in sorted(A):
            for b in sorted(B - {a}):
                got[a, b].append(n)
    drawn = {q[:2] for q in LINKS}; feed = {k: [n for n in v if n in supply] for k, v in got.items() if set(v) & supply}; sig = {k: [n for n in v if n not in supply] for k, v in got.items() if set(v) - supply}
    assert set(sig) == drawn, ("arrows and wires disagree", set(sig) ^ drawn); assert {q[:2] for q in SUPPLY} <= set(feed), set(feed)
    parts = collections.defaultdict(list)
    for a, b in name:
        k = owner(a, b, name[a, b])
        if a not in parts[k]:
            parts[k].append(a)
    return sig, feed, parts


def figure(sig, feed):
    W, H = 4 * PX + CW, TOP + 5 * PY + CH + 8; o = []
    for i, (a, b, spec, way, what, step) in enumerate(LINKS):
        d, x, y = path(a, b, spec); n = len(sig[a, b]); m = "way" if way else "aux"
        o.append(f'<g class="ln {m}" data-l="{i}"><path class="hl" d="{d}"/><path class="w" d="{d}" marker-end="url(#ar-{m})"/><text class="n" x="{x:g}" y="{y:g}" text-anchor="middle">{n}</text></g>')
    for i, (a, b, spec, step) in enumerate(SUPPLY):
        d, _, _ = path(a, b, spec); o.append(f'<g class="ln sup" data-l="{len(LINKS) + i}"><path class="hl" d="{d}"/><path class="w" d="{d}" marker-end="url(#ar-sup)"/></g>')
    for k, (t, what, _, sec, col, row, high) in BLOCKS.items():
        x, y, h = c(k), r(k), CH + (high - 1) * PY; m = y + h / 2 + 5 - 9 * (len(t) - 1)
        o.append(f'<g class="bk" data-b="{k}" tabindex="0" role="button" aria-label="{escape(" ".join(t))}"><rect x="{x}" y="{y}" width="{CW}" height="{h}"/><rect class="tint" x="{x}" y="{y}" width="{CW}" height="{h}"/>' + "".join(f'<text x="{x + CW / 2:g}" y="{m + 18 * i:g}" text-anchor="middle">{escape(s)}</text>' for i, s in enumerate(t)) + "</g>")
    mk = "".join(f'<marker id="ar-{k}" class="ar {k}" viewBox="0 0 8 8" refX="7.4" refY="4" markerUnits="userSpaceOnUse" markerWidth="11" markerHeight="11" orient="auto"><path d="M0 .6 8 4 0 7.4z"/></marker>' for k in ("way", "aux", "sup", "on"))
    return f'<svg id="map" class="bkm" viewBox="-20 0 {W + 66} {H}" style="--w:{W + 66}px" role="group" aria-label="Карта связей: блоки карты и провода между ними"><defs>{mk}</defs>' + "".join(o) + "</svg>"


def data(sig, feed, parts, index, routes):
    """for the page: blocks with their parts, links with their nets and the step of a walk that explains them"""
    ids = list(BLOCKS); links = []; order = lambda v: [index[n] for n in sorted(v, key=lambda n: (len(n), n))]
    def step(nets_, w, i):
        have = {n for v in routes[w]["steps"][i]["v"] for n, _, _ in v}; assert have & set(nets_), ("the step does not show this link", w, i, nets_[:3]); return w, i
    for a, b, _, way, what, st in LINKS:
        links.append([ids.index(a), ids.index(b), what, *step(sig[a, b], *st), order(sig[a, b])])
    where = {n: (w, i) for w in routes for i, s in enumerate(routes[w]["steps"]) for n, _, _ in s["v"][0]}
    drawn = {q[:2]: q[3] for q in SUPPLY}
    for a, b in [*drawn, *(k for k in feed if k not in drawn)]:
        links.append([ids.index(a), ids.index(b), "", *(step(feed[a, b], *drawn[a, b]) if (a, b) in drawn else where[feed[a, b][0]]), order(feed[a, b])])
    return dict(blocks=[[k, " ".join(v[0]), v[1], v[3], sorted(parts[k], key=lambda x: (len(x), x))] for k, v in BLOCKS.items()], links=links, drawn=len(LINKS) + len(SUPPLY))
