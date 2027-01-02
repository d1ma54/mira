"""Fans: the switch of their supply, their speed, their tachometers; the bus of the front panel"""
import tones as T
from common import caption, meter, probe, row
from draw import CODE, ROLE, Sheet


def power():
    """the protected switch of 24 V and the wire of the speed"""
    s = Sheet("fan1", 117, 63, {}); y = 18
    s.port((14, y), "24 В", "l", "+24V", big=1); row(s, 22, y, 1, "C113"); caption(s, 22, y, "Запас", "C113", "100 нФ")
    s.chip("U104", 48, 10, 20, 43, l="VS@8 IN@22 DIAG_EN@27", r="OUT@8 FAULT@21 CL@26 DELAY@36", b="GND@10", title="t", val="", role="Выключатель|с защитой", knife="VS OUT"); s.knife("U104", 50, 66, y); s.note(58, 24.3, "ключ: замкнут,|пока ток в норме", a="middle", size=CODE, step=1.8, cls="say")
    s.wire((14, y), "U104.VS", main=1); s.wire("U104.OUT", (96, None), main=1); s.port((96, y), "24 В|вентиляторам", "r", T.FAN, big=1, sub="в слот"); s.arrow(34, y); s.arrow(82, y)
    s.port((14, 37), "включить", "l", "FAN_EN", sub="от контроллера"); s.part("R112", 20, 43, "v", "r", "Держит ноль,|пока нет команды", val=""); s.part("R122", 33, 37, "h-", "t", "Бережёт|контроллер", val=""); s.wire((14, 37), "R122.2"); s.wire("R112.1", (None, 37)); s.gnd("R112.2"); s.wire("R122.1", "U104.DIAG_EN"); s.wire("U104.IN", (42, None), (None, 37))
    s.part("R123", 82, 27, "v", "r", "Держит 3,3 В,|пока нет аварии", val=""); s.vcc("R123.1"); s.wire("R123.2", (None, 31)); s.wire("U104.FAULT", (96, None)); s.port((96, 31), "авария", "r", "FAN_FLT_N", sub="контроллеру")
    s.part("R121", 74, 40, "v", "r", "Ток не больше 1 А", val=""); s.wire("U104.CL", (74, None), "R121.1"); s.part("C114", 74, 51, "v", "r", "Ждёт 0,15 с,|потом отключает", val=""); s.wire("U104.DELAY", (71, None), (None, 47), (74, None), "C114.1") if 0 else s.wire("U104.DELAY", (74, None), "C114.1"); s.gnd("R121.2", "C114.2", "U104.GND")
    s.legend(4, 60.5, "gnd", "aon")
    return s


def speed():
    """the wire of the speed: one transistor for four fans"""
    s = Sheet("fan4", 117, 56, {}); z = 27; q = 14; s.tone = lambda n: "sigb" if n == s.pins_of["Q105", "3"] else T.tone(n)
    s.port((18, z), "скорость", "l", "FAN_PWM_DRV", sub="от контроллера"); s.part("R113", 26, z + 6, "v", "r", "Контроллер молчит:|полная скорость", val=""); s.part("R124", 40, z, "h-", "t", "Бережёт|контроллер", val=""); s.wire((18, z), "R124.2"); s.wire("R113.1", (None, z)); s.gnd("R113.2")
    s.part("Q105", 60, z, "v", "", ""); s.wire("R124.1", "Q105.G"); s.gnd("Q105.S"); s.wire("Q105.D", (None, q), (92, None)); s.port((92, q), "скорость", "r", "Q105.D", sub="в слот, сразу|четырём вентиляторам"); s.note(59, 15.4, "Прижимает провод|к нулю и отпускает", a="end", cls="role", size=ROLE, bold=600, step=1.95); s.note(59, 19.3, "Q105 · BSS138", a="end", cls="code")
    s.plate(66, 23, 115, 44.5, "Что видно на этом проводе"); s.wire((78, q), (78, 23))
    s.scope(70, 30, 17, "pulses", "Крутятся тихо", "провод дольше прижат", net="Q105.D", duty=.14); s.scope(94, 30, 17, "pulses", "Крутятся быстро", "провод дольше отпущен", net="Q105.D", duty=.5)
    s.legend(4, 53.5, "gnd")
    return s


def bus(key, rows, rn, pulls, u, h, left, right, up="Держит 3,3 В,|пока не прижат", more="Тоже держит"):
    """equal wires one under another, from the slot on the left to the controller on the right; the clamp hangs below them"""
    s = Sheet(key, 117, h, {u: "Срезает|всплески"}, low=.93); y0, dy = 13, 12; n = len(rows); yc = y0 + dy * n - 1
    for i, (unit, net, words, pin, inn) in enumerate(rows):
        y = y0 + dy * i; pull, side = pulls[i]; s.port((23, y), words, "l", net if side else f"{u}.{pin}", sub=left if isinstance(left, str) else left[i], inn=inn == 2, both=inn == 1); s.part(rn, 57, y, "h", "t", "", val="", unit=unit); s.wire((23, y), (54, y)); s.wire((60, y), (95, y)); s.port((95, y), ("контроллеру", "контроллер", "от контроллера")[inn], "r", f"{u}.{pin}" if side else net, inn=inn == 2, both=inn == 1)
        x = 34 if side else 84; s.part(pull, x, y - 4, "v", "r", up if i == 0 else more, val=""); s.vcc(f"{pull}.1"); s.wire(f"{pull}.2", (None, y))
    return s, y0, dy, yc


def tacho():
    """four wires of the tachometers: pull-up, resistor, clamp, controller"""
    rows = [(i + 1, f"Net-(J101-FAN_TACH{i + 1})", f"обороты {i + 1}", q, 0) for i, q in enumerate((1, 6, 4, 3))]; s, y0, dy, yc = bus("fan2", rows, "RN101", [(f"R{114 + i}", 1) for i in range(4)], "U105", 86, "вентилятор, из слота", "")
    X = (67, 73, 79, 85); s.chip("U105", 61, yc + 3, 30, 14, t=" ".join(f"#{q}@{x - 61}:{i + 1}" for i, (x, q) in enumerate(zip(X, (1, 6, 4, 3)))), l="VBUS@6", b="GND@15", title=4.4, val=""); s.vcc((44, yc + 7)); s.wire("U105.VBUS", (55, None), (None, yc + 7), (44, None)); s.part("C116", 49, yc + 10, "v", "l", "Запас", val=""); s.wire("C116.1", (None, yc + 7)); s.gnd("U105.GND", "C116.2")
    for i, (x, q) in enumerate(zip(X, (1, 6, 4, 3))): s.wire((x, y0 + dy * i), f"U105.{q}")
    s.note(57, 6.6, "Бережёт|контроллер", a="middle", cls="role", size=ROLE, bold=600, step=1.95); s.legend(4, 84, "gnd", "aon")
    return s


def panel():
    """the bus of the front panel: clamp at the slot, resistor in series, pull-up, controller"""
    rows = [(1, "IND_SDA", "числа", 6, 1), (2, "IND_SCL", "такт", 4, 2), (3, "IND_INT_N", "вызов", 3, 0)]; s, y0, dy, yc = bus("fan3", rows, "RN102", [("R407", 0), ("R406", 0), ("R408", 0)], "U106", 74, ("плата индикации,|туда и обратно", "плате индикации", "плата индикации"), "", up="Держат 3,3 В, когда|никто не говорит", more="")
    X = (30, 36, 42); s.tone = lambda n: {"IND_SDA": "sigb", "IND_SCL": "sigc"}.get(n.split("/")[-1].split("-")[-1].rstrip(")"), T.tone(n)); s.chip("U106", 24, yc + 3, 24, 14, t=" ".join(f"#{q}@{x - 24}:{w}" for x, q, w in zip(X, (6, 4, 3), ("числа", "такт", "вызов"))), l="VBUS@6", b="GND@12", title=4.4, val=""); s.vcc((9, yc + 7)); s.wire("U106.VBUS", (18, None), (None, yc + 7), (9, None)); s.part("C117", 13, yc + 10, "v", "l", "Запас", val=""); s.wire("C117.1", (None, yc + 7)); s.gnd("U106.GND", "C117.2")
    for i, (x, q) in enumerate(zip(X, (6, 4, 3))): s.wire((x, y0 + dy * i), f"U106.{q}")
    s.note(57, 6.6, "Бережёт|контроллер", a="middle", cls="role", size=ROLE, bold=600, step=1.95); s.legend(4, 72, "gnd", "aon")
    return s


def make():
    return [power(), speed(), tacho(), panel()]
