"""STOP and the permit: three drawings of one chain"""
import tones as T
from common import caption, meter, probe, row
from draw import CODE, ROLE, Sheet


def loops():
    """two loops of the button; each is cleaned and goes three ways"""
    s = Sheet("arm1", 117, 86.5, {}, low=.86); one = {s.pins_of["J101", "218"], *(s.pins_of["U407", q] for q in "24")}; two = {s.pins_of["J101", "220"], *(s.pins_of["U409", q] for q in "24")}; s.tone = lambda n: "sigb" if n in one else "sigc" if n in two else T.tone(n)      # the two wires of the button: each has its colour
    for y, net, name, r0, r1, c, u, unit, k, pin, tp in ((19, "STOP_A", "провод A", "R418", "R419", "C404", "U407", 3, -1, "B", "TP404"), (57, "STOP_B", "провод B", "R420", "R421", "C405", "U409", 4, 1, "A", "TP405")):
        s.part(r0, 21.5, y + 6, "v", "r", "Провод оборван:|тоже «стоп»", val=""); s.part(r1, 42, y, "h", "t", "Чтобы вход|не сгорел", val=""); s.part(c, 50, y + 6, "v", "l", "Глотает|помехи", val=""); s.chip(u, 55, y - 4, 11, 8, l="A@4:_", r="Y@4:_", unit=1, title="t", val="", role="Чистит")
        s.port((17, y), f"кнопка STOP,|{name}", "l", net, sub="из слота"); s.wire((17, y), f"{r1}.1"); s.wire(f"{r0}.1", (None, y)); s.wire(f"{r1}.2", f"{u}.A"); s.wire(f"{c}.1", (None, y)); s.gnd(f"{r0}.2", f"{c}.2"); probe(s, tp, 31, y)
        s.part("RN402", 74, y + 7 * k, "v-" if k < 0 else "v", "r", "Контроллер|только слушает", val="", unit=unit, hold=str(9 - unit)); s.wire((74, y), (74, y + 4 * k)); s.arrow(74, y + 2.4 * k, "u" if k < 0 else "d"); s.port(f"RN402.{unit}", "копия|контроллеру", "t" if k < 0 else "b", f"RN402.{unit}")
        s.wire(f"{u}.Y", (93, None)); s.port((93, y), "в схему|разрешения", "r", f"{u}.Y", to="arm2", sub="ноль запрещает"); s.wire((82, y), (82, 38 + 4 * k), (84, None))
    s.chip("U408", 86, 30, 13, 16, l="B@4:_ C@8:_ A@12:_", r="Y@8:_", unit=1, title="t", val="", role="Все три «да»?"); s.port((103.5, 38), "включить|±18 В", "r", "EN_18", to="p18c"); s.wire("U408.Y", (103.5, None))
    s.chip("U405", 59, 31.5, 13, 16, l="#9@1.8:_ #12@5.9:_ #13@10:_ #10@14.1:_", r="#8@6.5:_", unit=2, title=8.6, val="", role="Все четыре|«да»?", show="U405B"); s.wire("U405.8", "U408.C"); s.note(78.9, 36.7, "третье «да»", a="middle")
    for pin, words in (("9", "контроллер просит ±18 В"), ("12", "+5 В в норме"), ("13", "+3,3 В в норме"), ("10", "датчики молчат")):
        q = s.pin[f"U405.{pin}"]; s.port((52, q[1] / s.low), words, "l", f"U405.{pin}"); s.wire((52, q[1] / s.low), f"U405.{pin}")
    s.plate(3, 71, 62, 82, ""); s.note(5, 75, "Питание U407, U408, U409", cls="role", size=ROLE, bold=600); s.note(5, 77.2, "у каждой свой запас: C409, C415, C416"); s.vcc((42, 74)); s.wire((42, 74), (56, None)); row(s, 46, 74, 5, "C409", "C415", "C416")
    s.legend(4, 84.3, "gnd", "aon")
    return s


def permit():
    """eight conditions and two loops: all at once, then the controller may set the permit"""
    s = Sheet("arm2", 117, 76, {"U405": "Все десять|«да»?"}); yes = {s.pins_of["U405", "6"], s.pins_of["U406", "5"], s.full("ARM_OK")}; low = {s.pins_of["U404", "6"], s.pins_of["U404", "8"]}; s.tone = lambda n: "sigb" if n in yes else "sigc" if n in low else T.tone(n); num = {1: dict(A=1, B=2, C=4, D=5), 2: dict(A=9, B=10, C=12, D=13)}
    for top, unit, sig in ((2, 1, (("PG_IN", "1. 24 В в норме", "A"), ("PG_5V", "2. +5 В в норме", "B"), ("PG_3V3", "3. +3,3 В в норме", "C"), ("PG_P18", "4. +18 В в норме", "D"))), (31, 2, (("FAULT_N", "5. на картах нет аварии", "C"), ("PG_N18", "6. −18 В в норме", "A"), ("U404.10", "7. плата Zynq жива", "B"), ("U404.13", "8. контроллер согласен", "D")))):
        s.chip("U404", 33, top, 15, 18.5, l=" ".join(f"#{num[unit][p]}@{2.5 + 4.5 * i}:_" for i, (*_, p) in enumerate(sig)), r=f"#{ {1: 6, 2: 8}[unit]}@9.25:_", unit=unit, title=6.5, val="", role=("1–4: все|«да»?" if unit == 1 else "5–8: все|«да»?"), show="U404" + " AB"[unit])
        for net, words, p in sig:
            y = s.pin[f"U404.{num[unit][p]}"][1]; s.port((26, y), words, "l", net); s.wire((26, y), f"U404.{num[unit][p]}")
    s.chip("U405", 59, 33.5, 14, 28, l="A@3:_ B@6.75:_ C@19.5:_ D@24:_", r="Y@10:_", unit=1, title=11, val=""); s.wire("U404.6", (54, None), (None, 36.5), "U405.A"); s.wire("U404.8", "U405.B")
    for p, words in (("C", "9. STOP отпущен, провод A"), ("D", "10. STOP отпущен, провод B")):
        y = s.at(f"U405.{p}")[1]; s.port((52, y), words, "l", f"U405.{p}", to="arm1"); s.wire((52, y), f"U405.{p}")
    s.chip("U406", 79, 27, 16, 27, l="CLR@16.5 CLK@21.5", t="D@8", r="Q@8", unit=1, title=10.8, val="", role="Помнит", partial=1); s.vcc("U406.D"); s.wire("U405.Y", "U406.CLR"); s.part("TP403", 75.9, 43.5, "v", "t", "", val="")
    k = 48.5; s.port((72, 66), "контроллер просит|разрешить", "l", "U406.CLK"); s.wire((72, 66), (76, None), (None, k), "U406.CLK"); s.part("R414", 86.5, 66, "h", "t", "Держит ноль,|пока нет просьбы", val=""); s.wire("R414.1", (76, None)); s.wire("R414.2", (93, None)); s.gnd((93, 66))
    x, y = 105, 35; s.part("R416", 99.8, y, "h", "t", "Бережёт|выход", val="", dy=-.3); s.wire("U406.Q", "R416.1", main=1); s.wire("R416.2", (x, None), main=1); s.wire((x, y), (112, None), (None, y + 5)); s.part("R417", 112, y + 8, "v", "b", "Держит|«нельзя»", val="", dy=.5); s.gnd("R417.2")
    s.part("R425", x, 19, "v", "l", "Контроллер только|слушает", val=""); s.wire("R425.2", (None, y)); s.port((x, 14), "контроллеру", "t", "R425.1", sub="копия"); s.wire((x, 14), "R425.1"); s.wire((x, y), (x, 60), main=1); s.arrow(x, 48, "d"); s.port((x, 60), "можно|работать", "b", "ARM_OK", big=1, sub="в слот, всем картам"); s.part("TP401", 100, 54, "v", "t", "", val=""); s.wire((100, 54), (x, None))
    s.part("R413", 29.5, 27, "v", "l", "Держит 3,3 В,|пока аварии нет", val=""); s.vcc("R413.1"); s.wire("R413.2", (None, 33.5)); s.legend(4, 73.5, "gnd", "aon", way=0)
    return s


def zynq():
    """the board with the Zynq shows that it is alive; silence is remembered"""
    s = Sheet("arm3", 117, 68, {}); y = 26; kick = s.full("WDOG"); alive = {s.pins_of["U406", "9"], s.pins_of["R424", "1"]}; s.tone = lambda n: "sigb" if n == kick else "sigc" if n in alive else T.tone(n)
    s.port((19, y), "толчки от|платы Zynq", "l", "WDOG", sub="из слота"); s.part("R422", 25, y + 6, "v", "b", "Без платы Zynq|толчков нет", val=""); s.wire("R422.1", (None, y)); s.gnd("R422.2")
    s.chip("U403", 36, 18, 22, 20, l="WDI@8", r="RESET@6 WDO@10", t="VDD@4 SET1@12.5 CWD@19.2", b="GND@11", title="", val=""); s.part("R411", 55.2, 12, "v", "r", "Задаёт|0,2 секунды", val=""); s.vcc("U403.VDD"); s.vcc("U403.SET1"); s.vcc("R411.1"); s.wire("R411.2", "U403.CWD"); s.gnd("U403.GND")
    s.note(47, 45, "Сторож: нет толчков|0,2 секунды, значит|плата зависла", a="middle", cls="role", size=ROLE, bold=600, step=1.95); s.note(47, 50.9, "U403 · TPS3851", a="middle", cls="code")
    s.wire((19, y), "U403.WDI"); s.wire("U403.RESET", (61, None), (None, 28)); s.part("R412", 63, 21, "v", "r", "Держит 3,3 В,|пока нет тревоги", val=""); s.vcc("R412.1"); s.wire("R412.2", (None, 28))
    s.chip("U406", 81, 20, 16, 24, l="CLR@8 CLK@20", t="D@8", r="Q@4.5", unit=2, title=12, val="", role="Помнит:|жива ли", partial=1); s.vcc("U406.12"); s.wire((60, 28), "U406.13"); s.wire((34, y), (34, 55), (74, None), (None, 40), "U406.11"); s.note(36, 53.8, "каждый толчок: «снова жива»", cls="role", size=ROLE, bold=600); s.arrow(55, 55); s.note(71.3, 31.4, "хоть одна беда:|здесь ноль", a="middle", cls="role", size=ROLE, bold=600, step=1.95); s.arrow(76, 28); s.arrow(31, y)
    s.wire("U406.9", (103, None)); s.port((103, 24.5), "да:|Zynq жива", "r", "U406.9", to="arm2", sub="схеме STOP"); s.part("R424", 101, 33, "v-", "r", "Бережёт|контроллер", val=""); s.wire("R424.2", (None, 24.5)); s.port((101, 46.5), "контроллеру", "b", "R424.1", sub="копия"); s.wire("R424.1", (101, 46.5)); s.vcc((12, 48)); s.wire((12, 48), (20, None)); row(s, 20, 48, 5, "C411"); caption(s, 20, 48, "Запас для U403", "C411")
    s.legend(4, 65.5, "gnd", "aon")
    return s


def make():
    return [loops(), permit(), zynq()]
