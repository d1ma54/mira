"""Standby 3.3 V: where it comes from and whom it feeds"""
import tones as T
from common import probe
from draw import CODE, ROLE, Sheet

SAY = {"F101": "Сгорит, если|внутри замкнёт", "D104": "Пускает 24 В|только внутрь", "C107": "Запас|на входе", "C112": "Маленький запас|вплотную к U103", "U103": "Преобразователь:|быстро включает|и выключает 24 В", "C108": "Питает|выключатель|внутри U103", "L101": "Дроссель:|сглаживает толчки",
       "C109": "Запас|на выходе", "R120": "Бережёт|огонёк", "D105": "Огонёк:|3,3 В есть"}
NUM = {"D104": 2, "U103": 3, "L101": 4}


def converter():
    s = Sheet("aon1", 118.5, 71, {**SAY, "D108": "Срезает|всплески"}, NUM); y = 36
    s.port((12.6, y), "24 В|из слота", "l", "F101.1", big=1, step=1)
    s.part("F101", 16.5, y, "h", "b", dx=3.2); s.part("D104", 23.8, y, "r", "t", dx=.6)
    s.part("C107", 30.3, y + 3, "v", "", ""); s.part("C112", 34.3, y + 3, "v", "", "")
    s.note(31.8, y + 9.6, "Запас", a="middle", cls="role", size=ROLE, bold=600); s.note(31.8, y + 11.5, "C107 · 2,2 мкФ|C112 · 100 нФ", a="middle", cls="code")
    s.chip("U103", 40.5, 22, 19, 28, l="VIN@14 EN@8.5", r="CB@5 SW@14 FB@24", b="GND@5", title="t", knife="VIN SW GND"); s.knives("U103", 45.5, 50.4, y, 50); s.note(55, 40.6, "то к 24 В,|то к земле", a="middle", size=CODE, step=1.8, cls="say")
    s.part("C108", 65.2, 27, "h", "t", dx=2.4)
    s.part("L101", 73.4, y, "h", "t", dx=6.2)
    s.part("R118", 78, y + 5, "v", "l", ""); s.part("R119", 78, y + 16, "v", "l", "Говорят U103,|сколько вольт|получилось")
    s.part("C109", 87, y + 3, "v", "b")
    s.part("R120", 105, y + 9, "v", "r"); s.part("D105", 105, y + 19, "d", "r", val=""); s.part("D108", 98, y + 3, "u", "b", val=""); probe(s, "TP108", 92.5, y)
    s.port((107, y), "3,3 В", "r", "+3V3_AON", big=1, step=5)
    s.wire((12.6, y), "F101.1", main=1); s.wire("F101.2", "D104.A", main=1); s.wire("D104.K", "U103.VIN", main=1); s.wire("U103.SW", "L101.1", main=1); s.wire("L101.2", (107, y), main=1)
    s.wire("U103.EN", (37.7, None), (None, y)); s.note(39.3, 27.1, "Включён|всегда", a="end"); s.wire("U103.CB", "C108.1"); s.wire("C108.2", (69.1, None), (None, y))
    s.wire("R118.1", (None, y)); s.wire("R118.2", "R119.1"); s.wire("U103.FB", (78, None)); s.wire("R120.1", (None, y)); s.wire("R120.2", "D105.A")
    s.gnd("C107.2", "C112.2", "U103.GND", "R119.2", "C109.2", "D105.K", "D108.A")
    s.arrow(20.9, y); s.arrow(28, y); s.arrow(64.4, y); s.arrow(82, y); s.arrow(102, y)
    s.scope(5, 4, 17, "1", "Ровные 24 В", "", "D104.A", top="24"); s.scope(64, 4, 17, "pulses", "Толчки: то 24 В, то 0", "до 400 тысяч раз в секунду", "U103.SW", top="24"); s.scope(98, 4, 16, ".14", "Ровные 3,3 В", "", "+3V3_AON", top="24")
    s.legend(4, 67, "gnd")
    return s


CAPS = "C401 C402 C403 C410 C411 C407 C408 C406 C409 C332 C106 C214 C228 C317 C318".split()
WHO = {"U401": "Контроллер|карты", "U402": "Сторож|контроллера", "U403": "Сторож|платы Zynq", "U404": "Все ли|в норме", "U405": "Итог: да|или нет", "U406": "Помнит|ответ", "U407": "STOP,|провод A", "U409": "STOP,|провод B", "U408": "Пускает|±18 В", "U305": "Следит:|−18 В",
       "U102": "Меряет|вход 24 В", "U202": "Меряет|+5 В", "U204": "Меряет|+3,3 В", "U302": "Меряет|+18 В", "U304": "Меряет|−18 В", "U205": "Стережёт|+5 В", "U206": "Стережёт|+3,3 В"}


def users():
    """one rail on three shelves: every chip that lives on 3.3 V, each with its own capacitor"""
    s = Sheet("aon2", 117, 86, WHO, low=.88)
    s.port((5, 5), "3,3 В", "t", "+3V3_AON", big=1); s.note(10.6, 3.9, "из преобразователя U103, одна линия на всех", size=ROLE)
    rows = [(6.5, "1. Включают карту и следят за ней", ["U401", "U402", "U403"]), (31.9, "2. Решают, можно ли ей работать", ["U404", "U405", "U406", "U407", "U409", "U408", "U305"]), (57.3, "3. Меряют вольты и амперы, стерегут от лишних вольт", ["U102", "U202", "U204", "U302", "U304", "U205", "U206"])]
    caps = dict(zip("U401 U402 U403 U404 U405 U406 U407 U409 U408 U305 U102 U202 U204 U302 U304 U205 U206".split(), ("C401", "C410", "C411", "C407", "C408", "C406", "C409", "C416", "C415", "C332", "C106", "C214", "C228", "C317", "C318", "C231", "C232")))
    for top, title, row in rows:
        s.plate(9, top, 115.5, top + 24.2, title); y = top + 4.6
        for i, ref in enumerate(row):
            i += ref in ("U402", "U403"); many = len(row) > 5; x = 11 + (15 if many else 20) * i; big = ref == "U401"; w = 17 if big else 9.4 if many else 13; P = [(u, q) for u, (_, ps) in s.lib.sym[s.lib.part[ref][0]].items() for q in ps]; unit = next(u for u, q in P if q["name"] in ("VDD", "VCC", "VS")); pw = next(q["name"] for u, q in P if u == unit and q["name"] in ("VDD", "VCC", "VS")); gd = next(q["num"] for u, q in P if u == unit and q["name"] in ("GND", "VSS"))
            s.chip(ref, x, y + 3.6, w, 11.2, t="VDD@3 VREF+@8.5 VBAT@14" if big else f"{pw}@{w / 2:g}", b=f"#{gd}@{w / 2:g}", val="", unit=unit, partial=1, nums=0, brief=1)
            for q in (3, 8.5, 14) if big else (w / 2,):
                s.wire((x + q, y + 1.6), (None, y))
            s.gnd(f"{ref}.{gd}")
            for j, c in enumerate(["C401", "C402", "C403"] if big else [caps[ref]]):
                cx = x + w + (3.4 if big else 2.7 if many else 3) + 5.4 * j; flip = s.net(c, "1") == "GND"; s.part(c, cx, y + 7, "v-" if flip else "v", "b", "", val=""); s.wire(f"{c}.{2 if flip else 1}", (None, y)); s.gnd(f"{c}.{1 if flip else 2}"); last = cx
        end = last if top > 7 else 95
        s.wire((5, 5) if top < 7 else (5, 11.1), (None, y), (end, None), main=1)
    s.port((95, 11.1), "в слот", "r", "+3V3_AON", sub="кнопке STOP|и плате индикации")
    s.legend(9.5, 84, "gnd", way=0); s.note(48, 84.6, "VDD, VCC, VS: вход питания микросхемы")
    return s


def make():
    return [converter(), users()]

