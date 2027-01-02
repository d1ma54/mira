"""The whole card on one page: how the supplies grow out of one another"""
from draw import CODE, ROLE, Sheet


def tree():
    s = Sheet("map", 120, 75.5); a, b, r, q = 20, 28.5, 61.5, 29; m = a + b / 2; bus = 55; Y = (9.8, 24.4, 39, 53.6, 68.2)
    s.tag(13.5, 12.5, "24 В|из слота", "v24", "l")
    s.line("v24", (13.5, 12.5), (a, None), main=1, arrows=[(17.9, 12.5, "r")], dots=[(15.4, 12.5)])
    s.block(a, 4, b, 17, "Защита входа", "не пускает|перепутанные провода,|большой ток", "U101", "in1", "v24")
    s.line("v24", (a + b, 12.5), (bus, None), (None, Y[-1]), (r, None), main=1, arrows=[(a + b + 3.4, 12.5, "r")] + [(bus + 3.7, y, "r") for y in Y], dots=[(bus, y) for y in Y[1:-1]])
    s.line("v24", (bus, 12.5), (None, Y[0]), (r, None), main=1)
    for y in Y[1:-1]:
        s.line("v24", (bus, y), (r, None), main=1)
    rows = [("+5 В", "понижает", "U201", "v5", "v5", "+5 В", "микросхемы карт"), ("+3,3 В", "понижает", "U203", "v3", "v3", "+3,3 В", "микросхемы карт"), ("+18 В", "понижает или повышает", "U301", "p18", "p18", "+18 В", "усилители"), ("−18 В", "переворачивает в минус", "U303", "n18", "n18", "−18 В", "усилители"), ("Вентиляторы", "не больше 1 А", "U104", "fan1", "v24", "24 В", "четыре вентилятора")]
    for y, (name, what, code, to, tone, out, whom) in zip(Y, rows):
        s.block(r, y - 5.6, q, 11.2, name, what, code, to, tone); s.line(tone, (r + q, y), (r + q + 7, None), main=1, arrows=[(r + q + 4, y, "r")]); s.tag(r + q + 7, y, out, tone, "r", sub="в слот:|" + whom)
    s.line("v24", (15.4, 12.5), (None, 31.8), (a, None), main=1, arrows=[(15.4, 23, "d"), (18, 31.8, "r")])
    for top, *what in ((25.3, "Дежурные 3,3 В", "есть всегда,|пока есть 24 В", "U103", "aon1"), (42.9, "Контроллер", "включает напряжения|по порядку, следит", "U401", "sup1"), (60.5, "STOP", "без программы|выключает ±18 В", "U404–U409", "arm1")):
        s.block(a, top, b, 13, *what, "aon")
    for y in (38.3, 55.9):
        s.line("aon", (m, y), (None, y + 4.6), main=1, arrows=[(m, y + 2.5, "d")])
    return s


def make():
    return [tree()]


def pages():
    return [dict(k="map", tab="map", name="Вся карта", title="Карта питания: из 24 В делает всё, что нужно прибору", lead="Слева приходят 24 В, справа уходят готовые напряжения. Нажми на любой блок, чтобы увидеть, что внутри.",
                 how=["Дежурные 3,3 В появляются первыми. От них просыпается контроллер и по очереди включает остальное."], sch=tree())]
