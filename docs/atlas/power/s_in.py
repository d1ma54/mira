"""The way of 24 V into the card: protection, the settings of the fuse, how the current is measured"""
import tones as T
from common import probe
from draw import CODE, ROLE, Sheet

SAY = {"D101": "Срезает|всплески", "Q101": "Дверь: не пускает,|если перепутаны|плюс и минус", "Q102": "Захлопывает дверь,|если ток пошёл назад", "U101": "Предохранитель:|рвёт цепь при|большом токе", "D102": "Ловит выброс|при отключении", "R109": "По нему|меряют ток", "C102": "Запас"}
NUM = {"Q101": 2, "U101": 3, "R109": 4}


def bank(s, x, y, title, *codes):
    """one caption for capacitors that do the same work"""
    s.note(x, y + 9.6, title, a="middle", cls="role", size=ROLE, bold=600); s.note(x, y + 9.6 + 1.95 * (title.count("|") + 1), "|".join(codes), a="middle", cls="code")


def way():
    s = Sheet("in1", 118.5, 68, SAY, NUM); y = 22
    s.port((12.4, y), "24 В|из слота", "l", "D101.1", big=1, step=1)
    s.part("D101", 16.5, y + 3, "u", "b", val="")
    s.part("C101", 24.5, y + 3, "v", "", ""); s.part("C118", 28.7, y + 3, "v", "", ""); s.part("C111", 32.9, y + 3, "v-", "", ""); bank(s, 28.7, y, "Запас заряда", "C101, C118", "по 2,2 мкФ", "C111 · 100 нФ")
    s.part("Q101", 46, y + 2, 90, "t", mir=1, dy=-.6)
    s.part("Q102", 42, y + 24, 90, "", mir=1); s.note(36.6, y + 21.6, "Захлопывает дверь,|если ток пошёл назад", a="end", cls="role", size=ROLE, bold=600, step=1.95); s.note(36.6, y + 25.4, "Q102 · BSS138", a="end", cls="code")
    s.part("C102", 55, y + 3, "v", "", ""); bank(s, 55, y, "Запас", "C102", "2,2 мкФ")
    s.chip("U101", 62, y - 7, 15.5, 44, l="IN@7 B_GATE@26 DRV@35 IN_SYS@40", r="OUT@7", b="GND@10", title="t", partial=1, knife="IN OUT"); s.knife("U101", 64, 75.5, y); s.note(69.75, 27.4, "пропускает ток,|пока он в норме", a="middle", size=CODE, step=1.8, cls="say")
    s.part("D102", 85.5, y + 3, "u", "b", val="")
    s.part("R109", 95, y, "h", "t")
    s.part("C104", 102.5, y + 3, "v", "", ""); s.part("C105", 107, y + 3, "v", "", ""); bank(s, 104.7, y, "Запас для всей карты", "C104 · 100 мкФ", "C105 · 10 мкФ")
    s.port((109.6, y), "24 В", "r", "+24V", big=1, step=5)
    s.wire((12.4, y), "Q101.S", main=1); s.wire("Q101.D", "U101.IN", main=1); s.wire("U101.OUT", "R109.1", main=1); s.wire("R109.2", (109.6, y), main=1)
    s.wire("Q101.G", "Q102.D"); s.wire((46, y + 19), "U101.B_GATE"); s.wire("Q102.S", (38, y)); s.wire("Q102.S", (38, y + 33), "U101.IN_SYS"); s.wire("Q102.G", "U101.DRV"); s.note(50, 57.6, "смотрит, сколько|вольт до двери", a="middle", step=1.75); s.arrow(54, 41, "l"); s.arrow(52, 50, "l")
    s.gnd("D101.2", "C101.2", "C118.2", "C111.1", "C102.2", "U101.GND", "D102.A", "C104.2", "C105.2")
    s.arrow(21.5, y); s.arrow(58.7, y); s.arrow(89, y)
    probe(s, "TP101", 34.2, y); probe(s, "TP103", 104.8, y); s.part("TP102", 9, 54.5, "v", "t", "", val=""); s.gnd("TP102.1"); s.note(12.5, 51, "На столе, без слота:|плюс 24 В на TP101,|минус на TP102")
    s.legend(4, 65.8, "gnd")
    return s


def rules():
    """what the fuse looks at and what it was told by resistors"""
    s = Sheet("in2", 117, 85.5, {}, low=.86)
    s.chip("U101", 50, 10, 17, 67, l="IN@5 UVLO@14.6 OVP@25 dVdT@36 ILIM@48 SHDN@61", r="OUT@5 PGTH@16 PGOOD@40 FLT@55", b="GND@8.5", role="Предохранитель", val="", title=29, partial=1, knife="IN OUT"); s.knife("U101", 52, 65.5, 15); s.port((42, 15), "вход: 24 В|от двери Q101", "l", "U101.1"); s.wire((42, 15), "U101.1", main=1)
    s.note(58.6, 19.1, "пропускает ток,|пока всё в норме", a="middle", size=CODE, step=1.8, cls="say")
    # the window of the input
    s.port((20, 8), "24 В из слота,|до двери Q101", "t", "D101.1")
    s.part("R101", 20, 16, "v", "l", ""); s.part("R102", 20, 29, "v", "l", ""); s.part("R103", 20, 40, "v", "l", "")
    s.wire((20, 8), "R101.1"); s.wire("R101.2", "R102.1"); s.wire((20, 24.6), "U101.UVLO"); s.wire("R102.2", "R103.1"); s.wire((20, 35), "U101.OVP"); s.gnd("R103.2")
    s.note(22, 21.6, "Меньше 16,5 В:|не включает", cls="role", size=ROLE, bold=600, step=1.95); s.note(22, 31.9, "Больше 32,6 В:|отключает", cls="role", size=ROLE, bold=600, step=1.95)
    s.part("C103", 42, 49, "v", "l", "Включает плавно,|за 0,05 секунды"); s.wire("C103.1", "U101.dVdT"); s.gnd("C103.2")
    s.part("R104", 46, 61, "v", "l", "Предел тока:|5 А"); s.wire("R104.1", "U101.ILIM"); s.gnd("R104.2")
    # what comes out
    s.part("R105", 76, 20.5, "v", "r", ""); s.part("R106", 76, 31.5, "v", "r", "")
    s.wire("U101.OUT", (76, None), (101, None), main=1); s.wire("R105.1", (76, 15)); s.wire("R105.2", "R106.1"); s.wire("U101.PGTH", (76, None)); s.gnd("R106.2"); s.note(78, 25.6, "Есть ли 24 В|на выходе", cls="role", size=ROLE, bold=600, step=1.95)
    s.part("R126", 95, 21, "v", "r", "Чтобы огонёк|не сгорел"); s.part("D109", 95, 30, "d", "r", "Огонёк:|24 В есть", val=""); s.wire("R126.1", (None, 15)); s.wire("R126.2", "D109.A"); s.gnd("D109.K")
    s.port((101, 15), "выход: 24 В", "r", "D102.K", big=1)
    for pin, pull, y, words, sub, inn, say in (("PGOOD", "R107", 50, "24 В в норме", "контроллеру|и схеме STOP", 0, "Держит 3,3 В,|пока всё в норме"), ("FLT", "R108", 65, "отключился", "контроллеру", 0, "Держит 3,3 В,|пока не отключился")):
        s.part(pull, 76, y - 4, "v", "r", say, val=""); s.vcc(f"{pull}.1"); s.wire(f"{pull}.2", (76, y)); s.wire(f"U101.{pin}", (93, None)); s.port((93, y), words, "r", f"U101.{pin}", sub=sub, inn=inn)
    s.port((20, 71), "выключить", "l", "U101.SHDN", sub="от контроллера|и датчиков"); s.wire((20, 71), "U101.SHDN"); s.part("R125", 27, 66.5, "v", "l", "Держит 3,3 В,|пока не выключают", val=""); s.vcc("R125.1"); s.wire("R125.2", (None, 71)); s.part("C115", 40, 74, "v-", "l", "Глотает|помехи", val=""); s.wire("C115.2", (40, 71)); s.gnd("C115.1", "U101.GND")
    probe(s, "TP111", 84.5, 50, "b"); s.legend(4, 83, "gnd", "aon")
    return s


def meter():
    """the shunt and the chip that reads it"""
    s = Sheet("in3", 104, 63.5, {"R109": "На нём теряется|10 мВ с каждого ампера", "U102": "Меряет|эту потерю|и вольты"}); y = 15
    s.port((22.5, y), "24 В после|предохранителя", "l", "D102.K", big=1); s.part("R109", 48, y, "h", "t"); s.port((80, y), "24 В|на всю карту", "r", "+24V", big=1)
    s.wire((22.5, y), "R109.1", main=1); s.wire("R109.2", (80, y), main=1); s.arrow(32, y); s.arrow(66, y)
    s.chip("U102", 38, 28, 28, 22.5, t="IN+@4 IN-@16 VBUS@23", l="VS@14", r="SDA@6 SCL@11.5 ALERT@17", b="A0@7 A1@13.5 GND@20", title=8.5)
    s.wire("U102.IN+", (None, y)); s.wire("U102.IN-", (None, y)); s.wire("U102.VBUS", (None, y))
    s.part("C106", 26, 45, "v", "l", "Запас|для U102"); s.wire("U102.VS", (26, None)); s.vcc((26, 42)); s.gnd("C106.2", "U102.A0", "U102.A1", "U102.GND")
    s.port((76, 34), "числа", "r", "MON_SDA", sub="контроллеру"); s.wire("U102.SDA", (76, None)); s.port((76, 39.5), "такт", "r", "MON_SCL", sub="от контроллера", inn=1); s.wire("U102.SCL", (76, None))
    s.port((76, 45), "отключить 24 В", "r", "EFUSE_SHDN_N", sub="это сделает U101,|если ток велик"); s.wire("U102.ALERT", (76, None))
    s.legend(4, 61, "gnd", "aon")
    return s


def make():
    return [way(), rules(), meter()]
