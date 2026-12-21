"""Power: stability of the +18 V and -18 V converters with the LC filter and the capacitors of the AFE cards.

Worst case over input voltage, load, capacitance of the AFE cards, ceramics under bias, ESR of both
electrolytics and damping of the inner current loop (the datasheets do not give the last one).
"""
from concurrent.futures import ProcessPoolExecutor

import smps

PM, GM, DIST = 50, 10, 0.5
ZMAX = 0.5 / 0.32                  # all 64 channels step by 5 mA, the rail may move by 0.5 V
RIPPLE = 10e-3


def run():
    rails = smps.rails()
    with ProcessPoolExecutor() as ex:
        res = list(ex.map(smps.worst, rails))
    rows, ok = [], True
    for r, w in zip(rails, res):
        good = w["pm"] >= PM and w["gm"] >= GM and w["dist"] >= DIST and w["z"] <= ZMAX
        ok &= good
        rows += [(f"{r.name}: запас по фазе", f"{w['pm']:.0f}°", f"худший из {w['n']} сочетаний"),
                 (f"{r.name}: запас по усилению", f"{w['gm']:.0f} дБ", f"расстояние до точки −1: {w['dist']:.2f}"),
                 (f"{r.name}: частота среза", f"{w['fmin'] / 1e3:.1f}–{w['fmax'] / 1e3:.1f} кГц", f"коррекция {r.rc / 1e3:g} кОм, {r.cc * 1e9:g} нФ, {r.cp * 1e12:g} пФ"),
                 (f"{r.name}: наибольшее выходное сопротивление у слота", f"{w['z']:.2f} Ом", "30 Гц – 180 кГц")]
    rip = [(vin, cl, smps.ripple_p18(rails[0], vin, cl)) for vin in (18, 24, 30) for cl in (0, 80e-6)]
    top = max(rip, key=lambda x: x[2][1])
    ok &= top[2][1] <= RIPPLE
    rows += [("+18 В: пульсации до фильтра", f"{max(x[2][0] for x in rip) * 1e3:.0f} мВ", "от пика до пика, 1,2 А"),
             ("+18 В: пульсации у слота", f"{top[2][1] * 1e3:.1f} мВ", f"худший случай, вход {top[0]} В; с картами AFE до {max(x[2][1] for x in rip if x[1]) * 1e3:.1f} мВ")]
    return {"name": "Питание: устойчивость ±18 В", "passed": bool(ok), "rows": rows,
            "limit": f"запас по фазе ≥ {PM}°, по усилению ≥ {GM} дБ, расстояние до −1 ≥ {DIST}, сопротивление ≤ {ZMAX:.1f} Ом, пульсации у слота ≤ {RIPPLE * 1e3:g} мВ"}
