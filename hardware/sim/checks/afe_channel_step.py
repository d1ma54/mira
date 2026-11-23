"""AFE: stability of channel CH0 on each range with line capacitance 10-300 pF (MIRA_02.05.00).

The DAC code steps by one DAC update (line 1.00 -> 1.25 V). The line voltage is checked for
overshoot, settling to 1 % of the step and residual ringing at the end of the window. The line
capacitance is the trace + connector + Crossbar + crossbar line (spec 3.8: 20-70 mm of trace).
The time to charge the line is limited by the range resistor: R x C_line on the slow ranges.
"""
from concurrent.futures import ThreadPoolExecutor

import afe_channel_dc as ch
import kicad2spice as k2s
import spice

CLINE = (10e-12, 100e-12, 300e-12)
V0, V1 = 1.0, 1.25
# range: (cell resistance, window, time step) — cell draws about half of the range at 1 V
RANGES = {1: (500.0, 40e-6, 10e-9), 2: (50e3, 200e-6, 50e-9), 3: (5e6, 20e-3, 2e-6)}
# Range 4 (200 MOhm) is left out: with the TI model ngspice stops ("timestep too small") a few
# hundred microseconds after the start. To be done with a simplified amplifier model (MIRA_08.02.00).
T0 = 10e-6
# Limits: overshoot of the line voltage and ringing at the end of the window, % of the step.
MAX_OVERSHOOT, MAX_RING = 10.0, 0.5


def deck(rng, rcell, cline, t, step, name):
    f = k2s.fragment(k2s.load(ch.SCH), sheet=ch.SHEET,
                     params={"U701": {"code": ch.code_for(V0), "code2": ch.code_for(V1), "tstep": f"{T0 + t / 4:.6g}"}})
    sw = [f"VR{k} RNG{k}_0 0 {5 if k == rng else 0}" for k in (1, 2, 3)]
    out = k2s.BUILD / f"{name}.dat"
    return "\n".join([
        f"* AFE CH0 step, range {rng}, line {cline * 1e12:g} pF", k2s.includes(f.libs),
        "VCC P15V 0 PWL(0 0 5u 15)", "VEE N15V 0 PWL(0 0 5u -15)", "V5 P5V 0 5", "V33 P3_3VA 0 3.3",
        "VCONN CONN0 0 PWL(0 0 6u 0 7u 3.3)", "VBLEED BLEED0 0 0", *sw,
        f.text, f"RCELL LINE0 0 {rcell}", f"CLINE LINE0 0 {cline}",
        ".options rshunt=1e14", f".tran {step} {T0 + t * 1.25:.6g} 0 {step} uic",
        ".control", "run", f"wrdata {out} v(LINE0)", "echo RESULT done 1", ".endc", ".end"]), out


def analyse(path, t_step, t_end):
    pts = []
    for line in path.read_text().split("\n"):
        p = line.split()
        if len(p) >= 2:
            pts.append((float(p[0]), float(p[1])))
    before = [v for t, v in pts if t_step - (t_step - T0) * 0.2 < t < t_step]
    after = [(t, v) for t, v in pts if t >= t_step]
    v0, vf = sum(before) / len(before), after[-1][1]
    dv = vf - v0
    over = (max(v for _, v in after) - vf) / dv * 100
    tail = [v for t, v in after if t > t_end - (t_end - t_step) * 0.1]
    ring = (max(tail) - min(tail)) / abs(dv) * 100
    out = [t for t, v in after if abs(v - vf) > 0.01 * abs(dv)]
    settle = (out[-1] - t_step) if out else 0.0
    return v0, vf, over, ring, settle


def one(args):
    rng, cline = args
    rcell, t, step = RANGES[rng]
    name = f"afe_step_{rng}_{cline * 1e12:g}p"
    text, out = deck(rng, rcell, cline, t, step, name)
    spice.run(name, text)
    return rng, cline, analyse(out, T0 + t / 4, T0 + t * 1.25)


def fmt_t(s):
    return f"{s * 1e6:.2f} мкс" if s < 1e-3 else f"{s * 1e3:.2f} мс"


def run():
    jobs = [(r, c) for r in RANGES for c in CLINE]
    with ThreadPoolExecutor(max_workers=8) as ex:
        res = list(ex.map(one, jobs))
    rows, ok = [], True
    for rng, cline, (v0, vf, over, ring, settle) in res:
        passed = over <= MAX_OVERSHOOT and ring <= MAX_RING
        ok &= passed
        rows.append((f"Предел {ch.FULL[rng]}, линия {cline * 1e12:g} пФ",
                     f"выброс {over:+.1f} %, установление до 1 % за {fmt_t(settle)}",
                     f"звон в конце {ring:.2f} %" + ("" if passed else " — **не годится**")))
    rows.append(("Предел 5 нА", "не считался", "ngspice не сходится с моделью TI; пересчитать с упрощённой моделью ОУ"))
    return {"name": "Канал CH0 AFE: устойчивость при ёмкости линии 10–300 пФ", "passed": ok,
            "limit": f"выброс ≤ {MAX_OVERSHOOT:g} % шага, звона в конце окна ≤ {MAX_RING:g} %", "rows": rows}
