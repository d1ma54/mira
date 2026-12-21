"""AFE: error of the current difference amplifier (U707, 4 x 10k 0.1 %) versus common mode.

I_FAST = V(OUT) - V(FB). Both inputs sit at the line voltage, so resistor mismatch turns the line
voltage into a false current. The check runs N random resistor sets (uniform within tolerance,
TCR uniform within +-25 ppm/C) in one deck, at 25 C and at 70 C, and reports:
  - common-mode error before calibration (what the 0.1 % parts give),
  - residual after a 25 C calibration of gain and common mode, at 70 C (what calibration leaves).
"""
import random
import statistics
from concurrent.futures import ThreadPoolExecutor

import kicad2spice as k2s
import spice

SCH = "hardware/AFE/MIRA_AFE.kicad_sch"
REFS = ["R714", "R715", "R716", "R717", "U707"]
N = 100
TCR = 25e-6
HOT = (10.0, 45.0)                           # drift after calibration: ±10 C in operation, 25 -> 70 C worst
# (Vcm, Vdiff) plateaus. Vcm is the line voltage: +-2.5 V working, +-5 V hardware (spec 3.4, 3.5).
STEPS = [(0, 0), (-5, 0), (-2.5, 0), (2.5, 0), (5, 0), (0, 1), (2.5, 1)]
FS = {"5 мА": (1e3, 5e-3), "50 мкА": (20e3, 50e-6), "500 нА": (2e6, 500e-9), "5 нА": (200e6, 5e-9)}


def deck(nl, seeds, temp_rise):
    parts, libs = [], set()
    for i, seed in enumerate(seeds):
        rnd = random.Random(seed)
        vary = lambda ref, v, tol, r=rnd: (v * (1 + r.uniform(-tol, tol)), r.uniform(-TCR, TCR))
        f = k2s.fragment(nl, refs=REFS, vary=vary, temp_rise=temp_rise, suffix=f"_{i}")
        libs |= f.libs
        parts += [f.text, f"EO_{i} OUT_{i} 0 vout 0 1", f"EF_{i} FB_{i} 0 vfb 0 1"]
    t, pv, pf, meas = 10e-6, ["0 0"], ["0 0"], []
    for j, (cm, d) in enumerate(STEPS):
        pv += [f"{t:.6g} {cm + d}", f"{t + 20e-6:.6g} {cm + d}"]
        pf += [f"{t:.6g} {cm}", f"{t + 20e-6:.6g} {cm}"]
        meas.append(t + 19e-6)
        t += 21e-6
    ctl = []
    for j, tm in enumerate(meas):
        for i in range(len(seeds)):
            ctl += [f"meas tran m{j}_{i} FIND v(FAST_A0_{i}) AT={tm:.6g}", f"echo RESULT m{j}_{i} $&m{j}_{i}"]
    return "\n".join([
        "* AFE difference amplifier Monte Carlo (generated from the schematic)", k2s.includes(libs),
        "VCC P15V 0 PWL(0 0 5u 15)", "VEE N15V 0 PWL(0 0 5u -15)",
        f"VV vout 0 PWL({' '.join(pv)})", f"VF vfb 0 PWL({' '.join(pf)})",
        *parts, f".temp {25 + temp_rise}", ".options rshunt=1e14", f".tran 100n {t:.6g}",
        ".control", "run", *ctl, ".endc", ".end"])


def solve(res, i):
    v = [res[f"m{j}_{i}"] for j in range(len(STEPS))]
    off = v[0]
    acm = (v[4] - v[1]) / 10                    # V per V of common mode, over +-5 V
    gain = v[5] - v[0]                          # diff gain at 1 V
    return off, acm, gain, v


CHUNK = 1                                    # one copy per deck: several TI models in one deck make ngspice cut the time step (4 copies: 25 s, 1 copy: 0.3 s)


def batch(nl, seeds, dt):
    """Run the copies in decks of CHUNK in parallel, return results indexed by the copy number."""
    parts = [seeds[i:i + CHUNK] for i in range(0, len(seeds), CHUNK)]
    with ThreadPoolExecutor(max_workers=8) as ex:
        outs = list(ex.map(lambda a: spice.run(f"afe_diffamp_dT{dt:g}_{a[0]}", deck(nl, a[1], dt)), enumerate(parts)))
    res = {}
    for c, out in enumerate(outs):
        for key, v in out.items():
            j, i = key[1:].split("_")
            res[f"m{j}_{c * CHUNK + int(i)}"] = v
    return res


def run():
    nl = k2s.load(SCH)
    seeds = list(range(1000, 1000 + N))
    cold = batch(nl, seeds, 0.0)
    hot = {dt: batch(nl, seeds, dt) for dt in HOT}
    acm, err25, resid = [], [], {dt: [] for dt in HOT}
    for i in range(N):
        o, a, g, v = solve(cold, i)
        acm.append(a)
        err25.append(max(abs(v[3] - o), abs(v[2] - o)))           # at +-2.5 V, offset removed
        # Calibrated: out = off + acm*Vcm + gain*Vd. Apply that model to the reading after the drift.
        for dt in HOT:
            v2 = solve(hot[dt], i)[3]
            resid[dt].append(max(abs(v2[3] - (o + a * 2.5)), abs(v2[6] - (o + a * 2.5 + g)), abs(v2[2] - (o - a * 2.5))))
    worst_acm = 2 * 0.001                        # analytic worst case for G = 1: 4t / (1 + G)
    e25, r10, r70 = max(err25), max(resid[10.0]), max(resid[45.0])
    rows = [("Синфазное усиление, максимум по 100 наборам", f"{max(map(abs, acm)) * 1e3:.2f} мВ/В",
             f"σ {statistics.pstdev(acm) * 1e3:.2f} мВ/В, худший случай по формуле {worst_acm * 1e3:.1f} мВ/В"),
            ("Ошибка при напряжении линии ±2,5 В без калибровки", f"{e25 * 1e3:.2f} мВ", "максимум по 100 наборам"),
            ("Остаток после калибровки, уход температуры ±10 °C", f"{r10 * 1e3:.2f} мВ", "ТКС ±25 ppm/°C, у каждого резистора свой"),
            ("Остаток после калибровки при 25 °C, работа при 70 °C", f"{r70 * 1e3:.2f} мВ", "то же, ΔT 45 °C")]
    for name, (r, fs) in FS.items():
        rows.append((f"Предел {name}: ложный ток при 2,5 В (без калибровки / ±10 °C / 45 °C)",
                     f"{e25 / r:.2g} / {r10 / r:.2g} / {r70 / r:.2g} А",
                     f"{e25 / (fs * r) * 100:.2f} / {r10 / (fs * r) * 100:.2f} / {r70 / (fs * r) * 100:.2f} % шкалы"))
    # Spec 3.9 (accuracy) is still open: provisional limit 0.1 % of a 1 V full scale after calibration,
    # with calibration in the working thermal state (drift within ±10 °C).
    limit = 1e-3
    return {"name": "AFE: ошибка разностного усилителя от синфазного напряжения (MIRA_12.05.00)", "passed": r10 <= limit,
            "limit": "остаток ≤ 1 мВ (0,1 % шкалы 1 В) в пределах ±10 °C от калибровки; временно, пока не решён ТЗ 3.9",
            "rows": rows}
