"""The controller: what it lives on, what it hears, what it commands"""
import tones as T
from common import caption, meter, probe, row
from draw import CODE, ROLE, Sheet


def life():
    """supply of the controller and the watchdog that resets it"""
    s = Sheet("sup1", 117, 70, {}); y = 9; s.tone = lambda n: "sigb" if n == s.pins_of["U402", "7"] else "sigc" if n in (s.pins_of["U402", "5"], s.pins_of["U401", "11"]) else T.tone(n)      # the kicks and the reset: each has its colour
    s.chip("U401", 74, 16, 20, 46, l="NRST@12 PC1@25 PF1@39", t="VDD@3.9:_ VREF+@11 VBAT@17.2:_", b="VSS@10", title=18.5, partial=1, role="Контроллер", val="")
    s.wire((77.9, y), (109, None)); s.vcc((77.9, y)); [s.wire(f"U401.{p}", (None, y)) for p in ("VDD", "VREF+", "VBAT")]; row(s, 100, y, 4.5, "C401", "C402", "C403"); caption(s, 104.5, y, "Запас", "C401, C402, C403")
    s.chip("U402", 8, 22, 25, 40, r="WDO@6 RESET@10 WDI@19 SET1@33", t="VDD@6", b="GND@12.5", title="", val=""); s.vcc((14, 13)); s.wire("U402.VDD", (None, 13), (26, None)); s.part("C410", 26, 16, "v", "r", "Запас", val=""); s.gnd("C410.2", "U402.GND", "U401.VSS")
    s.note(10, 41.6, "Сторож: ждёт|толчков. Нет их|1,6 секунды,|сбрасывает", cls="role", size=ROLE, bold=600, step=1.95); s.note(10, 49.4, "U402 · TPS3851", cls="code")
    s.wire("U402.WDO", "U401.NRST"); s.wire("U402.RESET", (37.5, None), (None, 28)); s.arrow(49.5, 28); s.note(43.5, 26.6, "сброс", a="middle", cls="role", size=ROLE, bold=600)
    s.part("R401", 55, 22.5, "v", "r", "Держит линию|спокойной", val=""); s.vcc("R401.1"); s.wire("R401.2", (None, 28)); s.part("C412", 66, 31, "v", "l", "Глотает|помехи", val=""); s.wire("C412.1", (None, 28)); s.gnd("C412.2")
    s.wire("U402.WDI", "U401.PC1"); s.arrow(36.5, 41, "l"); s.note(46, 39.6, "толчок: я жив", a="middle", cls="role", size=ROLE, bold=600); s.part("R427", 56, 44, "v", "r", "Без программы|толчков нет", val=""); s.gnd("R427.2")
    s.part("R402", 36.2, 51.5, "v", "r", "Держит сторожа|включённым", val=""); s.vcc("R402.1"); s.wire("R402.2", (None, 55)); s.part("R430", 57.5, 55, "h", "b", "Бережёт|контроллер", val=""); s.wire("U402.SET1", "R430.1"); s.wire("R430.2", "U401.PF1"); s.arrow(47, 55, "l"); s.note(66.3, 53.7, "не мешай", a="middle", cls="role", size=ROLE, bold=600)
    s.legend(4, 67.5, "gnd", "aon")
    return s


def program():
    """the plug for the program, two lamps"""
    s = Sheet("sup5", 122, 54, {}); s.tone = lambda n: "sigb" if n == s.pins_of["U402", "7"] else "sigc" if n in (s.pins_of["U402", "5"], s.pins_of["U401", "11"]) else T.tone(n)      # the same colours as on the page of the watchdog
    s.chip("J401", 8, 11, 24, 30, r="SWDIO@6:SWDIO SWCLK@12 NRST@18 WD_OFF@24", t="VTREF@12", b="GND@12", title="", val=""); s.vcc("J401.VTREF"); s.gnd("J401.GND"); s.note(10, 24, "Разъём|для|программы", cls="role", size=ROLE, bold=600, step=1.95); s.note(10, 29.8, "J401", cls="code")
    s.chip("U401", 66, 11, 21, 30, l="PA13/SWDIO@6:SWDIO PA14/SWCLK@12:SWCLK NRST@18 PF1@24", r="PC2@8 PC3@19", title=15, partial=1, brief=1, role="Контроллер", val="")
    for a, b, y, w in (("SWDIO", "PA13/SWDIO", 17, "программа"), ("SWCLK", "PA14/SWCLK", 23, "такт"), ("NRST", "NRST", 29, "начать сначала")):
        s.wire(f"J401.{a}", f"U401.{b}"); s.arrow(62, y); s.note(48, y - 1.1, w, a="middle", cls="role", size=ROLE, bold=600)
    s.part("R430", 57, 35, "h", "b", "Бережёт|контроллер", val=""); s.wire("J401.WD_OFF", "R430.1"); s.wire("R430.2", "U401.PF1"); s.arrow(62.6, 35); s.note(43, 33.9, "сторож, не мешай", a="middle", cls="role", size=ROLE, bold=600)
    for pin, r, d, w, q in (("PC2", "R409", "D401", "«OK», зелёный:|программа|работает", 19), ("PC3", "R410", "D402", "«ERR», красный:|ошибка", 30)):
        s.part(r, 95, q, "h", "t", "Чтобы огонёк|не сгорел", val=""); s.part(d, 103, q + 4, "d", "r", w, val=""); s.wire(f"U401.{pin}", f"{r}.1"); s.wire(f"{r}.2", (103, None), f"{d}.A"); s.gnd(f"{d}.K")
    s.legend(4, 51.5, "gnd", "aon")
    return s


def hears():
    """ten lines that say yes or no, each through its own 10 kOhm; two alarms"""
    s = Sheet("sup2", 108, 93, {}, low=.76)
    rows = [("плата Zynq жива", "U404.10", "R424", 1, "PB8", "arm3"), ("24 В в норме", "PG_IN", "RN401", 1, "PB5", ""), ("+5 В в норме", "PG_5V", "RN401", 2, "PB4", ""), ("+3,3 В в норме", "PG_3V3", "RN401", 3, "PB3", ""), ("+18 В в норме", "PG_P18", "RN401", 4, "PD6", ""),
            ("на картах нет аварии", "FAULT_N", "RN402", 1, "PD4", ""), ("−18 В в норме", "PG_N18", "RN402", 2, "PD3", ""), ("STOP отпущен, провод A", "RN402.6", "RN402", 3, "PD2", "arm1"), ("STOP отпущен, провод B", "RN402.5", "RN402", 4, "PD1", "arm1"),
            ("можно работать", "ARM_OK", "R425", 1, "PD0", "arm2"), ("предохранитель не сработал", "EFUSE_FLT_N", "", 1, "PC11", "in2"), ("у вентиляторов нет аварии", "FAN_FLT_N", "", 1, "PA7", "fan1")]
    y = [13.5 + 5.2 * i + 3.5 * (i > 0) + 4 * (i > 4) + 3.5 * (i > 8) + 3 * (i > 9) for i in range(len(rows))]
    s.chip("U401", 78, 8, 24, 80, l=" ".join(f"{r[4]}@{v - 8:g}" for r, v in zip(rows, y)), title=32, partial=1, role="Контроллер", val="")
    for (w, net, r, u, pin, to), v in zip(rows, y):
        s.port((36, v), w, "l", net, to=to)
        if r: s.part(r, 56, v, "h" if r[1] == "N" else "h-", "" if r[1] == "N" else "t", "", val="", unit=u); s.wire((36, v), (53, v)); s.wire((59, v), f"U401.{pin}")
        else: s.wire((36, v), f"U401.{pin}")
    [(s.pair(51.5, a - 2.1, 60.5, a + 17.7), s.note(56, a - 3, f"{r} · 4 × 10 кОм", a="middle", cls="code")) for a, r in ((y[1], "RN401"), (y[5], "RN402"))]; s.note(56, 5, "Берегут ответы от|сломанного контроллера", a="middle", cls="role", size=ROLE, bold=600, step=1.95); s.note(56, y[11] + 4.4, "Эти два идут только|контроллеру: резистор не нужен", a="middle")
    return s


def measures():
    """the bus with five meters, two thermistors, the minus"""
    s = Sheet("sup3", 117, 89.5, {}, low=.84); x = 4; who = (("U102", "24 В"), ("U202", "+5 В"), ("U204", "+3,3 В"), ("U302", "+18 В"), ("U304", "−18 В"))
    s.plate(2, 2, 73, 22, "Пять измерителей: сколько вольт и ампер")
    for i, (u, w) in enumerate(who):
        q = x + 13.6 * i; s.chip(u, q, 9, 12, 10, b="SCL@3 SDA@9", title=2.5, partial=1, role=w, val=""); s.wire(f"{u}.SCL", (None, 29)); s.wire(f"{u}.SDA", (None, 33))
    s.chip("U401", 90, 19, 22, 61, l="PB6/I2C1_SCL@10:PB6 PB7/I2C1_SDA@14:PB7 PA1/ADC1@27:PA1 PA2/ADC2@40:PA2 PA0/ADC0@55:PA0", title=32, partial=1, role="Контроллер", val="")
    s.wire((x + 3, 29), "U401.PB6/I2C1_SCL"); s.wire((x + 9, 33), "U401.PB7/I2C1_SDA"); s.part("R404", 78, 23, "v", "l", "", val=""); s.part("R405", 84, 23, "v", "r", "", val=""); s.note(81, 12.4, "Держат 3,3 В,|пока все молчат", a="middle", cls="role", size=ROLE, bold=600, step=1.95); s.note(76.5, 27.9, "такт", a="end"); s.note(76.5, 35, "числа", a="end")
    for r, v in (("R404", 29), ("R405", 33)): s.vcc(f"{r}.1"); s.wire(f"{r}.2", (None, v))
    for q, v, r, t, c, pin, w in ((26, 46, "R403", "TH401", "C413", "PA1/ADC1", "Греется рядом|с +5 и +3,3 В"), (55, 59, "R426", "TH402", "C414", "PA2/ADC2", "Греется рядом|с ±18 В")):
        s.part(r, q, v - 4, "v", "r", "Даёт ток|датчику", val=""); s.vcc(f"{r}.1"); s.part(t, q, v + 4, "v", "l", w, val=""); s.wire(f"{r}.2", f"{t}.1"); s.gnd(f"{t}.2"); s.wire((q, v), f"U401.{pin}"); s.part(c, q + 10, v + 4, "v", "r", "Глотает|помехи", val=""); s.wire(f"{c}.1", (None, v)); s.gnd(f"{c}.2")
    s.port((55, 74), "−18 В,|уменьшенные", "l", "VMON_N18", to="n18e", sub="с делителя R318, R319"); s.wire((55, 74), "U401.PA0/ADC0"); s.part("C339", 65, 78, "v", "r", "Глотает|помехи", val=""); s.wire("C339.1", (None, 74)); s.gnd("C339.2")
    s.legend(4, 87.2, "gnd", "aon")
    return s


def orders():
    """what the controller switches and what it says to the slot; a resistor keeps every order at no until the program runs"""
    s = Sheet("sup4", 117, 90, {}, low=.82); rows = [("PA4", "EN_5V", "включить +5 В", "v5b", "", ""), ("PA5", "EN_3V3", "включить +3,3 В", "v3b", "", ""), ("PC12", "U405.9", "просит ±18 В", "arm1", "R423", "у схемы STOP"), ("PB9", "U404.13", "согласен работать", "arm2", "R415", "говорит схеме STOP"), ("PD5", "U406.3", "просит разрешить", "arm2", "R414", "у схемы STOP"),
            ("PC4", "FAN_EN", "включить вентиляторы", "fan1", "", ""), ("PA8/TIM1_CH1", "FAN_PWM_DRV", "скорость вентиляторов", "fan1", "", ""), ("PC14", "EFUSE_SHDN_N", "отключить 24 В", "in2", "", "предохранителю U101")]
    y = [8, 14, 21, 33.5, 46, 58.5, 64.5, 75]
    s.chip("U401", 40, 3, 24, 79, r=" ".join(f"{q[0]}@{v - 3:g}" + (":PA8" if "/" in q[0] else "") for q, v in zip(rows, y)), l="PD8@9 PA9/USART1_TX@31:PA9 PA10/USART1_RX@40:PA10 PB1@55 PB0@62", title=36, partial=1, role="Контроллер", val="")
    for (pin, net, w, to, r, sub), v in zip(rows, y):
        if pin != "PC14": s.wire(f"U401.{pin}", (88, None))
        s.port((88, v), w, "r", net, to=to, sub=sub)
        if r: s.part(r, 67.6 + 5 * (r == "R415"), v + 5, "v", "r", "Держит ноль", val=""); s.wire(f"{r}.1", (None, v)); s.gnd(f"{r}.2")
    s.part("R429", 76, 75, "h", "t", "Чтобы и датчики|могли отключить", val=""); s.wire("U401.PC14", "R429.1"); s.wire("R429.2", (88, None))
    s.port((28, 12), "напряжения|готовы", "l", "PWR_EN", sub="в слот, плате Zynq", inn=1); s.wire((28, 12), "U401.PD8"); s.part("R428", 33, 16, "v", "b", "Держит|ноль", val=""); s.wire("R428.1", (None, 12)); s.gnd("R428.2")
    for v, net, pin, w, sub in ((34, "UART_TX", "PA9/USART1_TX", "говорит", "плате Zynq"), (43, "UART_RX", "PA10/USART1_RX", "слушает", "плату Zynq"), (58, "SLOT_TYPE0", "PB1", "в каком я слоте", "ответ слота, часть 1"), (65, "SLOT_TYPE1", "PB0", "в каком я слоте", "ответ слота, часть 2")):
        s.port((28, v), w, "l", net, sub=sub, inn=net == "UART_TX"); s.wire((28, v), f"U401.{pin}")
    s.legend(4, 87.5, "gnd")
    return s


def make():
    return [life(), program(), hears(), measures(), orders()]
