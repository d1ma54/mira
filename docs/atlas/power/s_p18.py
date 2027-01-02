"""+18 V: lowers or raises, with four switches"""
import tones as T
from common import caption, inside, knob, meter, probe, row
from draw import CODE, ROLE, Sheet


def way():
    """from 24 V to 18 V: two switches on the left, two inside U301; who opens them is told on the next sheet"""
    s = Sheet("p18a", 117, 70, {"L301": "Дроссель"}, {"L301": 3, "U301": 4}); y = 32; n = 45
    s.port((9.5, y), "24 В", "l", "+24V", big=1, step=1)
    row(s, 13.8, y, 3.9, "C303", "C304", "C305", "C306", "C333"); caption(s, 21.6, y, "Запас у входа", "C303–C305 · 10 мкФ", "C306, C333 · 100 нФ")
    s.part("Q301", 38, y - 2, 270, "", mir=1, unit=1); s.part("Q301", n + 2, 50, "v", "", mir=1, unit=2); s.part("L301", 58.5, y, "h", "b")
    s.chip("U301", 70, 15, 20, 44, l="SW2@17:_", r="VOUT@17", b="PGND@7.8", title="t", partial=1, role="Командует обеими|парами, правая|внутри неё", knife="SW2 VOUT PGND"); s.knives3("U301", 77.8, 81.2, 84.2, y, 40, 43.4, 59); s.pair(76, 21, 89.4, 53.5, inside="U301"); s.note(82.7, 23.4, "Правая пара:|сейчас просто|пропускает", a="middle", size=CODE, step=1.8, cls="say"); s.note(80.3, 40.4, "нижний:|к земле,|разомкнут", size=CODE, step=1.8); s.note(83.6, 36.2, "замкнут", a="middle", size=CODE); s.pair(33.6, 25.4, 50.6, 57); s.note(43.6, 36, "верхний:|к 24 В", a="end", size=CODE, step=1.8); s.note(43, 49.4, "нижний:|к земле", a="end", size=CODE, step=1.8)
    row(s, 92.6, y, 3.6, "C310", "C311", "C312", "C313", "C335"); caption(s, 99.8, y, "Делают ровным", "C310–C312 · 10 мкФ", "C313 · 100 мкФ", "C335 · 100 нФ")
    s.port((109, y), "18 В", "r", T.ISP, big=1, step=5)
    s.wire((9.5, y), "Q301.7", main=1); s.wire("Q301.1", "L301.1", main=1); s.wire("L301.2", "U301.SW2", main=1); s.wire("U301.VOUT", (109, y), main=1)
    s.wire("Q301.2", (None, 21.4)); s.port((s.at("Q301.2")[0], 21.4), "от U301", "t", "Net-(Q301A-G)"); s.wire("Q301.5", (None, y)); s.wire("Q301.4", (54, None)); s.port((54, s.at("Q301.4")[1]), "от U301", "r", "Net-(Q301B-G)", inn=1)
    s.gnd("Q301.3", "U301.PGND"); s.arrow(31, y); s.arrow(49.3, y); s.arrow(65, y); s.arrow(91.8, y)
    s.note(31.4, 22.4, "Левая пара: рубит|24 В на толчки", a="end", cls="role", size=ROLE, bold=600, step=1.95); s.note(31.4, 26.3, "Q301 · AO4828", a="end", cls="code"); s.over.append(s.badge(12.9, 21.8, 2))
    s.scope(5, 4, 17, "1", "Ровные 24 В", "", "+24V", top="24"); s.scope(49, 3, 17, "pulses", "Толчки: то 24 В, то 0", "400 тысяч раз в секунду", T.SW1, top="24", duty=.6); s.scope(97, 4, 17, ".75", "Ровные 18 В", "", "+18V", top="24")
    s.legend(4, 67.5, "gnd")
    return s


def gates():
    """who opens the switches: U301 holds a wire to both of the left pair. The current runs on through the coil and the pair inside U301"""
    s = Sheet("p18d", 117, 69, {}); q, n, m, a, b = 30, 28, 32, 16.5, 50; top, x = 11, 73
    s.port((n, a - 9), "24 В", "t", "+24V", big=1); s.part("Q301", q, a, "v", "", mir=1, unit=1); s.part("Q301", q, b, "v", "", mir=1, unit=2); s.wire((n, a - 9), "Q301.7", main=1); s.wire("Q301.1", (None, m), main=1); s.wire((n, m), "Q301.5"); s.gnd("Q301.3"); a, b = s.at("Q301.2")[1], s.at("Q301.4")[1]
    s.note(23.4, a - 1.4, "Верхний:|даёт 24 В", a="end", cls="role", size=ROLE, bold=600, step=1.95); s.note(23.4, a + 2.5, "Q301 · AO4828", a="end", cls="code"); s.note(23.4, b - 1.4, "Нижний:|даёт ноль", a="end", cls="role", size=ROLE, bold=600, step=1.95); s.note(23.4, b + 2.5, "Q301, вторая половина", a="end", cls="code")
    s.chip("U301", x, top, 28, 46, l=f"DR1H@{a - top} SW2@{m - top} DR1L@{b - top}", r=f"VOUT@{m - top}", title="t", partial=1, role="Командует|обеими парами", knife="SW2 VOUT")
    s.pair(85.2, 19.4, 99.8, 41.5, inside="U301"); s.through("U301", 92.5, m); s.note(92.5, 22.2, "Вторая пара,|внутри U301:|сейчас просто|пропускает", a="middle", size=CODE + .1, step=1.9, cls="say")
    s.part("R325", 50, a, "h", "t", "Меньше помех"); s.part("R326", 50, b, "h", "t", "Меньше помех"); s.wire("Q301.2", "R325.1"); s.wire("R325.2", "U301.DR1H"); s.wire("Q301.4", "R326.1"); s.wire("R326.2", "U301.DR1L"); s.arrow(67, a, "l"); s.arrow(67, b, "l"); s.note(63, a - 1.4, "команда", a="middle", cls="role", size=ROLE, bold=600); s.note(63, b - 1.4, "команда", a="middle", cls="role", size=ROLE, bold=600)
    s.part("L301", 56, m, "h", "b", "Дроссель", dy=.7); s.wire((n, m), "L301.1", main=1); s.wire("L301.2", "U301.SW2", main=1); s.arrow(39, m); s.port((107, m), "18 В", "r", T.ISP, big=1); s.wire("U301.VOUT", (107, m), main=1); s.arrow(103.6, m)
    s.part("R327", 20, m, "h-", "t", "Гасят дрожь"); s.part("C334", 12, m + 4.5, "v", "b", ""); s.wire((n, m), "R327.1"); s.wire("R327.2", (12, None), "C334.1"); s.gnd("C334.2")
    s.legend(4, 66.5, "gnd")
    return s


def lift():
    """the upper transistor while the push lasts: a capacitor that stands on the wire of the pushes gives the gate 5 V more than this wire has"""
    s = Sheet("p18e", 117, 62, {}); n, a, u, m = 29, 17, 31, 44; x, top, w, c, d = 61, 9, 27, 39, 47; up = {s.pins_of["U301", "22"], s.pins_of["U301", "2"], s.pins_of["Q301", "2"]}; s.tone = lambda q: "sigc" if q in up else "sig" if q in (T.SW2, s.pins_of["C302", "2"]) else T.tone(q)
    s.port((n, a - 9), "24 В", "t", "+24V", big=1); s.part("Q301", n + 2, a, "v", "", mir=1, unit=1); s.wire((n, a - 9), "Q301.7", main=1); s.wire("Q301.1", (None, 51), main=1); s.port((n, 51), "толчки", "b", T.SW1, big=1, sub="к дросселю L301"); s.arrow(n, 48, "d"); a = s.at("Q301.2")[1]
    s.note(24.4, a - 1.4, "Транзистор|включает 24 В", a="end", cls="role", size=ROLE, bold=600, step=1.95); s.note(24.4, a + 2.5, "Q301 · AO4828", a="end", cls="code"); s.note(n - 1.6, 34, "Идёт толчок:|здесь 24 В", a="end", cls="role", size=ROLE, bold=600, step=1.95)
    s.chip("U301", x, top, w, 43, l=f"DR1H@{a - top}:=команда BOOT1@{u - top}:=запас SW1@{m - top}:_", r=f"BOOT2@{c - top}:_ SW2@{d - top}:_", title=29.6, partial=1, role="Преобразователь", knife="DR1H BOOT1")
    X = x + 12; inside(s, "sigc", (x, a), (X, a), (X, (a + u) / 2 - 1.7)); inside(s, "sigc", (X, (a + u) / 2 + 1.7), (X, u), (x, u), arrow=(x + 9.6, u, "r")); s.inner.append(f'<g class="inside" data-r="U301">{knob(X, (a + u) / 2 - 1.7, (a + u) / 2 + 1.7, 0)}</g>'); s.note(X + 1.6, (a + u) / 2 - .4, "замкнут,|пока толчок", size=CODE, step=1.8, cls="say")
    s.part("R325", 44.5, a, "h", "b", "Меньше помех"); s.wire("Q301.2", "R325.1"); s.wire("R325.2", "U301.DR1H"); s.arrow(38, a, "l"); s.arrow(53.5, a, "l"); s.note(53, a - 1.5, "команда: 29 В", a="middle", cls="role", size=ROLE, bold=600)
    s.part("C301", 50.5, (u + m) / 2, "v-", "l", "Запас 5 В"); s.wire("U301.BOOT1", (50.5, None), "C301.2"); s.wire("C301.1", (None, m)); s.wire((n, m), "U301.SW1"); s.note(52, u - 1.3, "24 + 5 = 29 В", a="middle", cls="role", size=ROLE, bold=600); s.note(39.5, m - 1.1, "24 В", a="middle", cls="role", size=ROLE, bold=600)
    s.part("C302", 94, (c + d) / 2, "v-", "r", "Такой же запас|для выключателей|внутри U301"); s.wire("U301.BOOT2", (94, None), "C302.2"); s.wire("C302.1", (None, d)); s.wire("U301.SW2", (94, None))      # the other pair: the same capacitor once more
    s.legend(4, 59.5); s.tints(74, 59.5, (s.pins_of["U301", "22"], "29 В: команда «включись»"), (T.SW1, "толчки"))
    return s


def clean():
    """after the converter: how the current is measured, the last filter, the slot"""
    s = Sheet("p18b", 117, 68, {"R308": "По нему|меряют ток", "L302": "Дроссель:|не пускает помехи", "U302": "Меряет ток|и напряжение"}); y = 20
    s.port((22.5, y), "18 В из|преобразователя", "l", T.ISP, big=1); s.part("R308", 39, y, "h", "t"); s.part("L302", 61, y, "h", "t")
    row(s, 70, y, 4, "C314", "C315", "C316"); caption(s, 74, y, "Делают ровным", "C314, C315 · 10 мкФ", "C316 · 100 мкФ"); s.part("D304", 90, y + 3, "u", "b", "Не пускает|минус", val="")
    s.part("R309", 99, y + 8, "v", "r", "Чтобы огонёк|не сгорел"); s.part("D301", 99, y + 18, "d", "r", "Огонёк:|18 В есть", val=""); s.wire("R309.1", (None, y)); s.wire("R309.2", "D301.A")
    s.port((106, y), "+18 В", "r", "+18V", big=1, sub="в слот"); s.gnd("D304.A", "D301.K")
    s.wire((22.5, y), "R308.1", main=1); s.wire("R308.2", "L302.1", main=1); s.wire("L302.2", (106, y), main=1); s.arrow(28, y); s.arrow(53, y); s.arrow(94.5, y)
    s.part("C336", 39, y + 7, "h-", "b", "Глотает|помехи", val=""); s.wire("C336.1", (45, None)); s.wire("C336.2", (33, None))
    px, py, al = meter(s, "U302", "C317", 25, 36, y, 33, w=31, off=(8, 20, 27.2), to=37); probe(s, "TP106", 97, y); s.port((px, py), "выключить|±18 В", "r", al, sub="схеме STOP, если|+18 В не в норме"); s.legend(4, 65.5, "gnd", "aon")
    return s


def rules():
    """what the converter was told by the parts around it"""
    s = Sheet("p18c", 118, 88, {}, low=.84); y = 24
    s.chip("U301", 46, 10, 20, 69, l="VIN@5 EN/UVLO@14 VCC@25.5 FSW@42.6 DITH/SYNC@48.5 MODE@53.5", r="VOUT@5 FB@18 COMP@31.5 ILIM@49 PG@64", b="AGND@10", role="Преобразователь", title=34.3, partial=1, knife="VOUT"); s.port((37, 15), "24 В", "l", "+24V"); s.wire((37, 15), "U301.VIN")
    s.port((15, y), "разрешить|±18 В", "l", "EN_18", sub="от схемы STOP"); s.part("R301", 24, y + 7, "v", "r", "Держит ноль,|пока нет команды"); s.wire((15, y), "U301.EN/UVLO"); s.wire("R301.1", (None, y)); s.gnd("R301.2"); s.part("TP402", 42, y, "v", "t", "", val="")
    s.part("C307", 36, 41, "v", "l", "Запас для самой|микросхемы"); s.wire("U301.VCC", (36, None), "C307.1"); s.gnd("C307.2")
    s.part("R302", 36, 56, "v", "l", "400 тысяч толчков|в секунду"); s.wire("U301.FSW", (36, None), "R302.1"); s.gnd("R302.2")
    s.wire("U301.DITH/SYNC", (40, None), (None, 63.5), "U301.MODE"); s.gnd((40, 63.5)); s.note(38, 64.2, "ножки на земле: толчки|идут ровно, без пауз", a="end")
    x = 82; s.port((105, 15), "18 В", "r", T.ISP, big=1, sub="дальше датчик|тока и слот"); s.wire("U301.VOUT", (105, None), main=1); s.arrow(92, 15); s.part("R304", x, 21, "v", "l", ""); s.part("R305", x, 34, "v", "r", "Два резистора|говорят U301, сколько|вольт получилось"); s.wire((x, 15), "R304.1"); s.wire("R304.2", "R305.1"); s.wire("U301.FB", (x, None)); s.gnd("R305.2")
    s.plate(67.6, 17.6, 105.4, 41.3, ""); s.plate(67.6, 43.4, 105.4, 62.4, "")      # what works together stands on one plate, as on the board
    s.part("C309", 74, 48, "v", "l", "", val=""); s.part("R306", 82, 48, "v", "", "", val=""); s.part("C308", 82, 55.5, "v", "r", "", val=""); s.words2(83.8, 47, "Втроём: чтобы U301|не дёргал выход", "R306, C308, C309"); s.wire("U301.COMP", (82, None), "R306.1"); s.wire("C309.1", (None, 41.5)); s.wire("R306.2", "C308.1"); s.gnd("C309.2", "C308.2")
    s.part("R303", 73, 65, "v", "r", "Предел тока|дросселя: 6,6 А"); s.wire("U301.ILIM", (73, None), "R303.1"); s.gnd("R303.2", "U301.AGND")
    s.part("R307", 93, 69.5, "v", "r", "Держит 3,3 В,|пока всё в норме", dy=-.55); s.vcc("R307.1"); s.wire("R307.2", (None, 74)); s.wire("U301.PG", (97, None)); s.port((97, 74), "+18 В в норме", "r", "PG_P18", sub="контроллеру"); s.part("TP301", 69.6, 74, "v", "t", "", val="")
    s.legend(4, 85.5, "gnd", "aon")
    return s


def make():
    return [way(), gates(), lift(), clean(), rules()]
