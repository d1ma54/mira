"""Power: does EN_18 (3.3 V logic, gate U405B) really switch the -18 V converter on and off.

U303 sits with its ground on the -18 V output, so its EN pin is driven through a PNP level shifter (common base).
Before the start that output is at 0 V and the transistor has almost no voltage left: this is the corner that decides.
The parts are found by their connections. Every corner is solved exactly: active region first, saturation if the collector does not fit.
"""
from itertools import product

import kicad2spice as k2s

SCH = "hardware/Power/MIRA_Power.kicad_sch"
AON = (3.3 * 0.97, 3.3 * 1.03)             # +3V3_AON
VOH, VOL = (0.0, 0.1), 0.4                 # drop of the STM32 output at 0.3 mA; its low level
VBE = (0.50, 0.85)                         # MMBT3906 at 0.1-0.4 mA, +100...-40 C
HFE, VCES = (30, 300), (0.03, 0.25)        # cold minimum, warm maximum; saturation voltage
IEN_ON, IEN_OFF = (0.58e-6, 6.3e-6), (0.58e-6, 1.8e-6)   # the EN pin itself sources current, more above the threshold
EN_MIN, EN_MAX, EN_ABS = 1.1, 1.3, 8.4     # threshold limits and the absolute maximum, against the ground of the chip
TOL = (0.99, 1.01)


def circuit():
    """emitter, collector and base network of the transistor that drives EN of the -18 V converter"""
    c = k2s.load(SCH); val = lambda r: k2s.parse_value(c[r].value)[0]
    u = next(x for x in c.values() if x.part == "TPS54560"); en, gnd = u.pins["3"], u.pins["7"]
    q = next(x for r, x in c.items() if r.startswith("Q") and x.pins.get("3") == en); base, emit = q.pins["1"], q.pins["2"]
    res = lambda net: [(r, next(n for n in x.pins.values() if n != net)) for r, x in c.items() if r.startswith("R") and net in x.pins.values()]
    re = next(val(r) for r, n in res(emit) if n.endswith("EN_18")) if emit != "+3V3_AON" and res(emit) else None
    rc = next(val(r) for r, n in res(en) if n == gnd)
    top = [val(r) for r, n in res(base) if n == "+3V3_AON"]; bot = [val(r) for r, n in res(base) if n == "GND"]
    return dict(re=re, rc=rc, top=top[0] if top else None, bot=bot[0] if bot else None, base=base, emit=emit)


def v_en(k, von, ground, vaon, vbe, hfe, vces, ien, tr, tc, tt, tb):
    """voltage between EN and the ground of the converter; von is the level of EN_18, ground is the -18 V node"""
    re, rc = k["re"] * tr, k["rc"] * tc
    if k["top"] and k["bot"]: rt, rb = k["top"] * tt, k["bot"] * tb; vb, rth = vaon * rb / (rt + rb), rt * rb / (rt + rb)
    else: vb, rth = {"GND": 0.0, "+3V3_AON": vaon}[k["base"]], 0.0
    ie = (von - vb - vbe) / (re + rth / (hfe + 1))
    if ie <= 0: return rc * ien
    v = rc * (ie * hfe / (hfe + 1) + ien); ve = von - re * ie
    if ground + v <= ve - vces: return v
    # saturation: the emitter current splits between the base network and the collector resistor
    if rth == 0: return vb + vbe - vces - ground
    a = 1 / re + 1 / rth + 1 / rc; b = von / re + (vbe + vb) / rth + (vces + ground) / rc + ien
    return b / a - vces - ground


def corners(k, ground, on):
    for vaon, vbe, hfe, vces, tr, tc, tt, tb in product(AON, VBE, HFE, VCES, TOL, TOL, TOL, TOL):
        for lvl in ([vaon - d for d in VOH] if on else [0.0, VOL]):
            for ien in (IEN_ON if on else IEN_OFF): yield v_en(k, lvl, ground, vaon, vbe, hfe, vces, ien, tr, tc, tt, tb)


def run():
    k = circuit()
    if k["re"] is None:
        return {"name": "Питание: включение −18 В", "passed": False, "limit": "EN_N18 управляет эмиттером", "rows": [("Схема", "эмиттер без резистора", k["emit"])]}
    start, work, off = [list(corners(k, g, on)) for g, on in ((0.0, True), (-18.0, True), (0.0, False))]
    rows = [("Пуск, выход ещё 0 В: напряжение на EN", f"{min(start):.2f}…{max(start):.2f} В", f"порог включения не выше {EN_MAX} В"),
            ("Работа, выход −18 В: напряжение на EN", f"{min(work):.2f}…{max(work):.2f} В", f"порог {EN_MAX} В, предел вывода {EN_ABS} В"),
            ("Выключено: напряжение на EN", f"{max(off) * 1e3:.0f} мВ", f"порог выключения не ниже {EN_MIN} В")]
    return {"name": "Питание: включение −18 В", "passed": bool(min(start) > EN_MAX * 1.2 and min(work) > EN_MAX * 1.2 and max(work) < EN_ABS and max(off) < EN_MIN / 2), "rows": rows,
            "limit": f"включено ≥ {EN_MAX * 1.2:.2f} В (порог {EN_MAX} В и запас 20 %), не выше {EN_ABS} В; выключено ≤ {EN_MIN / 2:.2f} В"}
