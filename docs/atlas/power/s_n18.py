"""-18 V: a minus made of a plus. On the first sheet the height of a line is its voltage: 24 V above, zero in the middle, -18 V below"""
import math

import tones as T
from common import caption, grip, meter, probe, row
from draw import CODE, ROLE, Sheet, num, xy


def first():
    """the first move: the switch is closed, the choke gathers the current. Nothing else stands on the sheet"""
    s = Sheet("n18a", 117, 56, {"L303": "Дроссель:|копит ток"}, {"U303": 2, "L303": 3}); y = 25
    s.port((21, y), "24 В", "l", T.NIN, big=1, step=1)
    s.chip("U303", 37, y - 11, 19, 22, l="VIN@11", r="SW@11", title="t", partial=1, role="Выключатель:|сейчас включён", val="", show="U303 · TPS54360B", knife="VIN SW"); s.knife("U303", 39, 54.4, y)
    s.part("L303", 82, 32.5, "v", "r", dx=2.4); s.wire((21, y), "U303.VIN", main=1); s.wire("U303.SW", (82, None), "L303.1", main=1); s.wire("L303.2", (82, 41), main=1); s.gnd((82, 41)); s.words2(79.4, 40.6, "Ток уходит|в землю", "", a="end")
    s.arrow(29, y); s.arrow(61, y); s.arrow(77, y); s.arrow(82, 38.6, "d")
    s.scope2(84, 4, 24, 24, -18, "В точке А сейчас 24 В", "400 тысяч раз в секунду", T.SWN, now=24); s.mark(69, y, "А"); s.scope(6, 5, 15, "1", "На входе ровные 24 В", "", "+24V", top="24")
    s.legend(4, 53.5, "gnd", way=0); s.tints(69, 53.5, ("+24V", "24 В"), (T.SWN, "толчки"), ("GND", "земля"))
    return s


def second():
    """the second move: the switch is open, the current of the choke runs in a ring and pulls the lower wire down"""
    s = Sheet("n18f", 117, 64, {"L303": "Дроссель: гонит|ток дальше", "D302": "Пускает ток|только вверх"}, {"L303": 1, "D302": 3}); y, z, m = 17, 33, 52; x, u = 47, 70
    s.chip("U303", 9, y - 8, 20, 21, r="SW@8:=выход", title=13.4, partial=1, role="Выключатель:|сейчас выключен", val="", knife="SW"); s.knife("U303", 12, 28, y, open=1)
    s.wire("U303.SW", (x, None)); s.part("D302", x, 36, "u", "l", val="", dx=-.9); s.part("L303", u, 25, "v", "r", dx=2.4)
    s.wire("D302.K", (None, y), main=1); s.wire((x, y), (u, y), main=1); s.wire((u, y), "L303.1", main=1); s.wire("L303.2", (u, z), (100, None), main=1); s.gnd((100, z))
    for i, c in enumerate(("C326", "C327", "C328", "C329")):
        q = 83 + 4.3 * i; s.part(c, q, 42, "v", "", ""); s.wire(f"{c}.1", (None, z), main=1); s.wire(f"{c}.2", (None, m), main=1)
    s.wire((x, m), (95.9, m), main=1); s.wire((95.9, m), (106, m)); s.wire("D302.A", (None, m), main=1); s.port((106, m), "−18 В", "r", T.NEG, big=1)
    s.note(89.5, m + 3, "Здесь копится минус", a="middle", cls="role", size=ROLE, bold=600); s.over.append(s.badge(89.5 - 12, m + 2.4, 2)); s.note(89.5, m + 4.95, "C326–C328 · 10 мкФ|C329 · 100 мкФ", a="middle", cls="code")
    s.arrow(58, y); s.arrow(u, 30.5, "d"); s.arrow(77, z); s.arrow(72, m, "l"); s.arrow(58, m, "l"); s.arrow(x, 44, "u"); s.arrow(x, 25, "u"); s.words2(58.5, 41.5, "Ток бежит по кругу", "", a="middle")
    s.scope2(36, 2.5, 22, 24, -18, "В точке А сейчас −18 В", "", T.SWN, now=-18); s.note(60.4, 6.9, "время →", size=CODE); s.note(36, 1.6, "вольты", a="end", size=CODE); s.mark(52, y, "А")
    for i in range(4):
        s.arrow(83 + 4.3 * i, 36.8, "d")
    i = next(i for i, q in enumerate(s.parts) if q[0] == "D302"); q = s.parts[i]; s.parts[i] = (*q[:2], f'<g transform="translate({x * 10} 360) scale(1.55) translate({-x * 10} -360)">{q[2]}</g>', *q[3:])
    s.legend(4, 61.5, "gnd", way=0); s.tints(61, 61.5, (T.SWN, "толчки"), ("GND", "земля"), ("-18V", "−18 В"))
    return s


def clean():
    """the last filter and the slot"""
    s = Sheet("n18b", 117, 52, {}); z, m = 10, 30
    s.port((22.5, m), "−18 В из|преобразователя", "l", T.NEG, big=1); s.part("L304", 36, m, "h", "b", "Дроссель: не|пускает помехи", dy=.5)
    s.wire((22.5, m), "L304.1", main=1); s.wire("L304.2", (105, m), main=1); s.wire((50, z), (101, None)); s.gnd((101, z)); s.note(69, z - .9, "земля, 0 В", a="middle", size=CODE)
    for c, x in (("C330", 50), ("C331", 69)):
        s.part(c, x, 20, "v", "r", "Делает|ровным"); s.wire(f"{c}.1", (None, z)); s.wire(f"{c}.2", (None, m))
    s.part("D305", 89, 15.5, "d", "r", "Огонёк:|−18 В есть", val=""); s.part("R329", 89, 24, "v", "r", "Чтобы огонёк|не сгорел"); s.wire("D305.A", (None, z)); s.wire("D305.K", "R329.1"); s.wire("R329.2", (None, m))
    probe(s, "TP107", 99, m, "b"); s.port((105, m), "−18 В", "r", "-18V", big=1, sub="в слот")
    s.legend(4, 49.5, "gnd")
    return s


def guard():
    """the minus does not turn into a plus: what the amplifiers let through goes through the diode into the ground"""
    s = Sheet("n18s", 117, 47, {}); y, x = 17, 76
    s.block(4, y - 6, 27, 12, "Усилители в слоте", "к ним уже пришли|+18 В", z=1.02); s.part("L304", 53, y, 270, "b", "Дроссель: он|здесь по пути", dy=.5); s.wire((31, y), "L304.2", main=1); s.labels.append(((31, y), "-18V")); s.wire("L304.1", (x, y), main=1)
    s.part("D303", x, 27, "d", "r", "Уводит ток|в землю", val=""); s.wire("D303.A", (None, y), main=1); s.wire("D303.K", (None, 35.5), main=1); s.gnd((x, 35.5)); s.wire((x, y), (96, None)); s.port((96, y), "−18 В из|преобразователя", "r", T.NEG, sub="ещё не пришли", inn=1)
    s.arrow(41, y); s.arrow(66, y); s.arrow(x, 32, "d"); s.note(41.5, y - 3.7, "толкает провод|−18 В в плюс", a="middle", cls="role", size=ROLE, bold=600, step=1.95); s.note(x + 1.7, 37.1, "земля, 0 В", size=CODE); s.note(x, y - 1.4, "не выше 0,5 В", a="middle", cls="role", size=ROLE, bold=600)
    s.legend(4, 44.5, "gnd")
    return s


def check():
    """is the minus right: one divider sets two limits, the other makes a small plus of the minus; it stands between the limits, so no wire crosses another"""
    s = Sheet("n18e", 117, 66, {}); a, y, b = 16, 32, 48; now, lim = s.full("VMON_N18"), {s.pins_of["U305", "3"], s.pins_of["U305", "6"]}; s.tone = lambda n: "sigb" if n == now else "sigc" if n in lim else T.tone(n)
    s.part("R317", 20, 11, "v", "l", ""); s.vcc("R317.1"); s.part("R320", 20, y, "v", "l", "Три резистора|задают две|границы", dx=-.7); s.note(21.3, a - 1, "1,1 В: столько при −15,9 В", size=CODE); s.note(21.3, b + 2.2, "0,6 В: столько при −20 В", size=CODE); s.part("R321", 20, 53, "v", "l", ""); s.wire("R317.2", "R320.1"); s.wire("R320.2", "R321.1"); s.gnd("R321.2")
    s.part("R318", 37, 26.5, "v", "r", ""); s.note(39.8, 19.2, "Два резистора:|из −18 В делают|+0,8 В", cls="role", size=ROLE, bold=600, step=1.95); s.vcc("R318.1"); s.part("R319", 37, 36.5, "v", "r", ""); s.wire("R318.2", "R319.1"); s.wire("R319.2", (None, 40.5)); s.port((37, 40.5), "−18 В", "b", "-18V"); s.note(38.3, y - 1, "сейчас 0,8 В", size=CODE)
    s.chip("U305", 62, a - 3, 22, 12, l="+@3 -@9", r="OUT@6", unit=1, role="", val="", title=""); s.chip("U305", 62, b - 9, 22, 12, l="+@3 -@9", r="OUT@6", unit=2, role="", val="", title="")
    s.words2(71.6, a + .5, "Не слабее|−15,9 В?", "1,1 больше 0,8?|U305", a="middle"); s.words2(71.6, b - 5.5, "Не сильнее|−20 В?", "0,8 больше 0,6?|U305", a="middle")
    s.wire((20, a), "U305.3"); s.wire((20, b), "U305.6"); s.wire((37, y), (58, None), (None, a + 6), "U305.2"); s.wire((58, y), (None, b - 6), "U305.5"); s.part("C339", 52.9, 36, "v", "b", "Глотает|помехи", val=""); s.wire("C339.1", (None, y)); s.gnd("C339.2")
    s.part("R322", 90, 12.5, "v", "r", "Держит 3,3 В,|пока всё в норме", val=""); s.vcc("R322.1"); s.wire("R322.2", (None, b - 3)); s.wire("U305.1", (90, None)); s.wire("U305.7", (90, None)); s.wire((90, y), (97, None)); s.port((97, y), "−18 В|в норме", "r", "PG_N18", sub="контроллеру|и схеме STOP"); s.part("TP302", 94, y, "v", "t", "", val="")
    s.note(104.5, 42.6, "Питание U305", a="middle", cls="role", size=ROLE, bold=600); s.chip("U305", 96, 49, 9.5, 8, t="VCC@4.75", b="GND@4.75", unit=3, role="", val="", title="", nums=0); s.part("C332", 110.5, 51, "v", "b", "Запас", val=""); s.wire("U305.VCC", (None, 46.5), (110.5, None), "C332.1"); s.vcc((100.75, 46.5)); s.gnd("C332.2", "U305.GND")
    s.legend(4, 63.5, "gnd", "aon")
    return s


def command():
    """a weak jump on the wire must not start the converter: the transistor lets through only what is above 2.2 V"""
    s = Sheet("n18g", 117, 55, {}); x = 52; way = {s.full("EN_18"), s.pins_of["Q302", "2"], s.pins_of["Q302", "3"]}; s.tone = lambda n: "sigb" if n in way else "sigc" if n == s.pins_of["Q302", "1"] else T.tone(n)
    s.port((21, 11), "разрешить|±18 В", "l", "EN_18", big=1, sub="от схемы STOP"); s.part("R311", 36, 11, "h", "t", "Делает из 3,3 В|маленький ток"); s.wire((21, 11), "R311.1")
    s.part("Q302", x - 2, 28, 180, "", mir=1); s.wire("R311.2", (x, None), "Q302.E"); s.words2(x + 4.4, 26.6, "Пропускает, только|если команда|выше 2,2 В", "Q302 · MMBT3906"); b = s.at("Q302.B")[1]; s.note(x + .9, 23.6, "вход", size=CODE, cls="say"); s.note(x + .9, 35.2, "выход", size=CODE, cls="say")
    s.part("R323", 32, b - 6, "v", "r", ""); s.vcc("R323.1"); s.part("R324", 32, b + 6, "v", "r", ""); s.note(30, b - .2, "Делят 3,3 В|пополам", a="end", cls="role", size=ROLE, bold=600, step=1.95); s.wire("R323.2", "R324.1"); s.wire("Q302.B", (32, None)); s.gnd("R324.2"); s.note(40, b - 1, "1,6 В", a="middle", size=ROLE, cls="say", bold=600)
    s.port((x, 45), "маленький ток", "b", "Q302.C", big=1, sub="включает преобразователь U303", to="n18r"); s.wire("Q302.C", (x, 45)); s.arrow(45, 11); s.arrow(x, 18.5, "d"); s.arrow(x, 39, "d")
    v = lambda u: 39 - u * 8; s.note(97.5, 7.5, "Что пропустит Q302", a="middle", cls="role", size=ROLE, bold=600)
    for u, h, t, w, k in ((91.5, 3.3, "команда|3,3 В", "sigb", "проходит"), (104, 1, "помеха|1 В", "gnd", "нет")):
        s.over.append(f'<g class="osc t-{w}"><path class="wave" style="stroke-width:30;stroke-linecap:butt" d="M{xy((u, 39))}V{num(v(h))}"/></g>'); s.solid.append(([u - 1.6, v(h), u + 1.6, 39], t)); s.note(u, 41.6, t, a="middle", cls="say", size=CODE, step=1.85); s.note(u, v(h) - 1, k, a="middle", cls="say", size=CODE, bold=600)
    s.over.append(f'<g class="osc t-sigc"><path class="zero" style="stroke:var(--c);stroke-width:2;stroke-dasharray:7 5" d="M{xy((86.5, v(2.2)))}H{num(110)}"/><path class="zero" style="stroke-dasharray:none" d="M{xy((86.5, 39))}H{num(110)}"/></g>'); s.note(110.6, v(2.2) + .6, "2,2 В", size=CODE, cls="say", bold=600); s.note(110.6, 39.6, "0 В", size=CODE)
    s.legend(4, 53.5, "gnd", "aon", way=0); s.tints(72, 53.5, (s.full("EN_18"), "команда"), (s.pins_of["Q302", "1"], "1,6 В"))
    return s


def lift():
    """what «on» means for a chip that stands on -18 V: 3 V above this wire, and R312 makes them from the small current"""
    s = Sheet("n18r", 117, 50, {}); s.tone = lambda n: "sigb" if n == s.pins_of["Q302", "3"] else T.tone(n); m, e, x = 41, 17, 48
    s.port((26, e), "маленький ток", "l", "Q302.C", big=1, sub="от Q302, пока есть команда", to="n18g"); s.chip("U303", 78, e - 9, 27, 21, l="EN@9", b="GND@13:=вместо_земли", role="Преобразователь", title=3, partial=1, val="")
    s.wire((26, e), "U303.EN"); s.part("R312", x, 28, "v", "l", "На нём из тока|появляются 3 В"); s.wire((x, e), "R312.1"); s.wire("R312.2", (None, m)); s.note(50, e - 1.4, "на 3 В выше, чем −18 В", cls="role", size=ROLE, bold=600); s.arrow(36, e); s.arrow(72, e); s.arrow(x, 22, "d")
    s.wire("U303.GND", (None, m)); s.wire((26, m), (108, m), main=1); s.port((26, m), "−18 В", "l", T.NEG, big=1, sub="вместо земли у U303"); s.legend(4, 48.5, way=0); s.tints(30, 48.5, (s.pins_of["Q302", "3"], "команда"), (T.NEG, "−18 В"))
    return s


def volts():
    """how the converter knows that it gives -18 V: two resistors between the ground and the -18 V line share the 18 volts, the chip looks at the small part"""
    s = Sheet("n18c", 117, 62, {}); fb = s.pins_of["U303", "5"]; s.tone = lambda n: "sigb" if n == fb else T.tone(n); m, j, x, top, n = 53, 81, 14, 12, 31
    s.chip("U303", x, top, 30, 30, r=f"FB@{n - top}", b="GND@15:=считает_от_−18_В", role="Преобразователь", title=5, partial=1)
    s.port((j, 6), "0 В", "t", "GND", sub="земля карты"); s.part("R314", j, 17, "v", "r", "Забирает 17,2 В"); s.part("R315", j, 42, "v", "r", "Оставляет 0,8 В"); s.wire((j, 6), "R314.1"); s.wire("R314.2", "R315.1"); s.wire("U303.FB", (j, None)); s.wire("R315.2", (None, m)); s.arrow(61, n, "l")
    s.note(62.5, n - 1.4, "на 0,8 В выше, чем −18 В", a="middle", cls="role", size=ROLE, bold=600); s.note(62.5, n + 2.6, "меньше 0,8 — U303 добавит,|больше — убавит", a="middle", size=CODE, cls="say", step=1.8)
    s.wire("U303.GND", (None, m)); s.wire((x + 15, m), (97, m), main=1); s.port((97, m), "−18 В", "r", T.NEG, big=1, sub="то, что вышло")
    s.legend(4, 60, way=0); s.tints(30, 60, (fb, "0,8 В"), (T.NEG, "−18 В"))
    return s


def soft():
    """three parts make the corrections of the converter slow: two small pictures show the output without them and with them"""
    s = Sheet("n18m", 117, 58, {}); s.tone = lambda n: "sigb" if n == s.pins_of["C325", "1"] else T.tone(n); m, c = 49, 24
    s.chip("U303", 6, 10, 26, 30, r=f"COMP@{c - 10}:=плавность", b="GND@13:=вместо_земли", role="Преобразователь", title=4, partial=1)
    s.part("C325", 45, 37, "v", "r", ""); s.part("R316", 61, 31, "v", "r", ""); s.part("C324", 61, 41, "v", "r", ""); s.wire("U303.COMP", (61, None), "R316.1"); s.wire("C325.1", (None, c)); s.wire("R316.2", "C324.1"); s.wire("C324.2", (None, m)); s.wire("C325.2", (None, m)); s.wire("U303.GND", (None, m))
    s.wire((16, m), (61, m)); s.port((16, m), "−18 В", "l", T.NEG, big=1); s.note(53, 17.4, "Втроём: чтобы U303|не дёргал выход", a="middle", cls="role", size=ROLE, bold=600, step=1.95)
    for y, t, f in ((9, "Без них выход качается", lambda u: math.sin(u * 30)), (33, "С ними возвращается ровно", lambda u: math.exp(-u * 11) * (1 - math.exp(-u * 60)))):
        x, w, h = 89, 24, 8; d = "L".join(xy((x + w * i / 120, y + h / 2 + h / 2 * (f(i / 120 - .15) if i > 18 else 0))) for i in range(121))
        s.over.append(f'<g class="osc t-{T.tone(T.NEG)}"><path class="zero" d="M{xy((x, y + h / 2))}H{num(x + w)}"/><path class="wave" d="M{d}"/></g>'); s.solid.append(([x, y, x + w, y + h], t)); s.note(x, y + h + 3.2, t, cls="say", size=ROLE, bold=600); s.note(x - .8, y + h / 2 + .6, "−18 В", a="end", size=CODE)
    s.note(92.6, 5, "в слоте взяли|больше тока", a="middle", size=CODE); s.over.append(f'<g class="osc"><path class="zero" d="M{xy((92.6, 8))}V{num(17.6)}M{xy((92.6, 31))}V{num(41.6)}"/></g>'); s.legend(4, 56, way=0); s.tints(44, 56, (s.pins_of["C325", "1"], "плавность"), (T.NEG, "−18 В"))
    return s


def pace():
    """what the converter needs at its input: a store for the jerks of the current and a pace; the zero of this chip is the -18 V line"""
    s = Sheet("n18h", 117, 62, {}); beat = s.pins_of["R313", "1"]; s.tone = lambda n: "sigb" if n == beat else T.tone(n); m = 53; y = 15; l, r = 46, 70
    s.chip("U303", l, 8, r - l, 38, l="VIN@7 RT/CLK@20", r="SW@7", b="GND@12:=вместо_земли", role="Преобразователь", title=24, partial=1, knife="VIN SW"); s.knife("U303", l + 2, r - 2, y, click=1); s.note((l + r) / 2, y + 3.5, "выключатель щёлкает", a="middle", size=CODE)
    s.port((11, y), "24 В", "l", T.NIN, big=1); s.wire((11, y), "U303.VIN", main=1); s.arrow(37, y)
    for i, q in enumerate(("C322", "C337")):
        s.part(q, 15 + 5 * i, 32, "v", "", ""); s.wire((15 + 5 * i, y), f"{q}.1"); s.wire(f"{q}.2", (None, m))
    s.words2(23, 30.6, "Запас|у входа", "C322 · 10 мкФ|C337 · 100 нФ")
    s.part("R313", 40, 42, "v", "l", "Ритм:|400 тысяч|раз в секунду"); s.wire("U303.RT/CLK", (40, None), "R313.1"); s.wire("R313.2", (None, m)); s.wire("U303.GND", (None, m))
    s.wire("U303.SW", (97.6, None), main=1); s.labels.append((s.at("U303.SW"), s.pins_of["U303", "8"])); s.arrow(80, y); s.block(97.6, y - 4.6, 17.4, 9.2, "L303 и D302", "из толчков|делают −18 В", to="n18f", z=1); s.line(T.tone(T.NEG), (106.3, y + 4.6), (106.3, m), main=1, dots=((106.3, m),))
    s.part("R328", 90, 30, "v", "l", "", val=""); s.part("C338", 90, 40, "v", "l", "", val=""); s.wire((90, y), "R328.1"); s.wire("R328.2", "C338.1"); s.wire("C338.2", (None, m)); s.note(87.2, 33.6, "свободные|места: пока|не нужны", a="end", cls="code", step=1.8)
    s.wire((15, m), (108, m)); s.port((108, m), "−18 В", "r", T.NEG, big=1); s.note(60, m + 2.6, "Вместо земли у U303 провод −18 В", cls="role", size=ROLE, bold=600)
    s.legend(4, 60)
    return s


def hold():
    """the switch of the chip while the push lasts"""
    s = Sheet("n18k", 117, 56.5, {}); up = s.pins_of["C323", "1"]; s.tone = lambda n: "sigc" if n == up else T.tone(n)
    grip(s, "U303", "VIN", "SW", "BOOT", "C323", T.NIN, 6, "L303 и D302", "из толчков|делают −18 В", "n18f"); s.labels.append((s.at("U303.SW"), s.pins_of["U303", "8"])); s.tints(24, 54, (T.NIN, "24 В"), (s.pins_of["U303", "8"], "толчки, сейчас 24 В"), (up, "30 В: держат выключатель")); return s



def current():
    """how much the converter takes"""
    s = Sheet("n18d", 117, 69, {"R310": "На нём теряется|25 мВ с каждого ампера", "U304": "Меряет ток|и напряжение"}); y = 15
    s.port((21, y), "24 В", "l", "+24V", big=1); s.part("R310", 42, y, "h", "t"); s.port((95, y), "к U303: он|делает −18 В", "r", T.NIN, big=1); s.wire((21, y), "R310.1", main=1); s.wire("R310.2", (95, y), main=1); s.arrow(30, y); s.arrow(61, y); s.arrow(88, y); row(s, 73, y, 4, "C319", "C320", "C321"); s.words2(83.6, 19.6, "Запас", "C319–C321|3 по 10 мкФ")
    px, py, al = meter(s, "U304", "C318", 29, 29, y, 0, w=28, off=(8, 18), to=39, alert=26.5); s.port((21, 48), "−18 В,|уменьшенные", "l", "VMON_N18", sub="с делителя R318, R319"); s.wire("U304.VBUS", (21, None))
    s.part("R330", px - 7.5, py - 4, "v-", "r", "Держит 3,3 В,|пока всё в норме", val=""); s.vcc("R330.2"); s.wire("R330.1", (None, py)); s.port((px, py), "выключить|±18 В", "r", al, sub="схеме STOP, если|−18 В не в норме")
    s.legend(4, 66.5, "gnd", "aon")
    return s


def make():
    return [first(), second(), clean(), guard(), command(), lift(), volts(), soft(), pace(), hold(), check(), current()]
