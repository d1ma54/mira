"""AFE: channel CH0 with the line disconnected (CONN = 0: the Hi-Z and discharge states).

While the line is disconnected the amplifier sees its own output only through R712 (10 MOhm). R712 and the
input capacitance of the SENSE node delay the feedback, and on ranges 1-3 the loop has no phase margin left:
OUT swings almost from rail to rail. The line itself is disconnected and does not see it.
The check runs the real sequence: line at 1 V, disconnect, reconnect.
  - ranges left as they were: the swing of OUT, without and with 0.05 pF of stray capacitance across R712
    (the board probably has it, but nothing in the design guarantees it), reported for information;
  - the firmware rule: the register write that clears CONN also sets RNG1-3 = 1 (range 5 nA). C707 then
    corrects the loop. OUT has to settle and the line has to come back to 1 V after the reconnect.
"""
from concurrent.futures import ThreadPoolExecutor

import afe_channel_dc as ch
import kicad2spice as k2s
import spice

SIMPLE = {"OPA197xDBV": "OPA197_SIMPLE"}     # the TI model does not converge with 200 MOhm, see afe_channel_step
RCELL = {1: 500.0, 2: 50e3, 3: 5e6}
T_OFF, T_ON, T_END = 0.6e-3, 10.6e-3, 11.6e-3
C_SENSE, C_F = 2e-12, 3e-12                  # stray capacitance of the two nodes to ground (estimate)
MAX_PP, MAX_SETTLE = 10e-3, 10e-3            # OUT with the rule: swing at the end, V, and settling time, s


def deck(rng, rule, stray, name):
    f = k2s.fragment(k2s.load(ch.SCH), sheet=ch.SHEET, models=SIMPLE, params={"U701": {"code": ch.code_for(1.0)}})
    pwl = lambda a, b: f"PWL(0 {a} {T_OFF} {a} {T_OFF + 2e-8:.9g} {b} {T_ON} {b} {T_ON + 2e-8:.9g} {a})"
    t_end = T_END if rule else T_OFF + 1.0e-3
    sw = [f"VR{k} RNG{k}_0 0 {pwl(0, 3.3 if rule else 0) if k == rng else 3.3}" for k in (1, 2, 3)]   # TMUX6111: ON with logic 0
    out = k2s.BUILD / f"{name}.dat"
    return "\n".join([
        f"* AFE CH0 disconnected line, range {rng}, rule {rule}", k2s.includes(f.libs),
        "VCC P15V 0 PWL(0 0 5u 15)", "VEE N15V 0 PWL(0 0 5u -15)", "V5 P5V 0 5", "V33 P3_3VA 0 3.3",
        f"VCONN CONN0 0 {pwl(3.3, 0)}", "VBLEED BLEED0 0 0", *sw, f.text,
        f"CPS SENSE 0 {C_SENSE}", f"CPF F 0 {C_F}", "CLINE LINE0 0 30p", f"RCELL LINE0 0 {RCELL[rng]}",
        *([f"CSTRAY F SENSE {stray}"] if stray else []),
        ".options rshunt=1e14", f".tran 200n {t_end} 0.5m 200n uic",
        ".control", "run", f"wrdata {out} v(OUT) v(LINE0)", "echo RESULT done 1", ".endc", ".end"]), out


def one(job):
    rng, rule, stray = job
    name = f"afe_hiz_{rng}_{int(rule)}_{(stray or 0) * 1e15:g}"
    text, out = deck(rng, rule, stray, name)
    spice.run(name, text, timeout=300)
    pts = [[float(x) for x in line.split()] for line in open(out) if line.strip()]
    off = [(t, v) for t, v, *_ in pts if T_OFF < t < (T_ON if rule else T_OFF + 1.0e-3)]
    t1 = off[-1][0]
    tail = [v for t, v in off if t > t1 - 0.3e-3]
    pp, mean = max(tail) - min(tail), sum(tail) / len(tail)
    cross = sum((a - mean) * (b - mean) < 0 for a, b in zip(tail, tail[1:]))
    far = [t for t, v in off if abs(v - mean) > MAX_PP]
    r = {"pp": pp, "f": cross / 2 / 0.3e-3, "settle": far[-1] - T_OFF if far else 0.0}
    if rule:
        back = [(p[0], p[3]) for p in pts if p[0] > T_ON]
        vf = back[-1][1]
        far = [t for t, v in back if abs(v - vf) > 0.01]
        r |= {"line": vf, "back": far[-1] - T_ON if far else 0.0}
    return r


def run():
    jobs = [(k, False, None) for k in RCELL] + [(k, False, 0.05e-12) for k in RCELL] + [(k, True, None) for k in RCELL]
    with ThreadPoolExecutor(max_workers=6) as ex:
        res = dict(zip(jobs, ex.map(one, jobs)))
    rows, ok = [], True
    for k in RCELL:
        a, b, c = res[k, False, None], res[k, False, 0.05e-12], res[k, True, None]
        rows.append((f"Предел {ch.FULL[k]} оставлен, линия отключена", f"размах OUT {a['pp']:.1f} В, {a['f'] / 1e3:.0f} кГц",
                     f"с паразитными 0,05 пФ на R712 размах {b['pp'] * 1e3:.1f} мВ"))
        passed = c["pp"] <= MAX_PP and c["settle"] <= MAX_SETTLE and abs(c["line"] - 1.0) < 0.01
        ok &= passed
        rows.append((f"С предела {ch.FULL[k]} по правилу (RNG1–3 = 1 той же записью)",
                     f"OUT успокаивается за {c['settle'] * 1e3:.1f} мс, размах в конце {c['pp'] * 1e3:.2f} мВ",
                     f"после возврата линия {c['line']:.3f} В, до 10 мВ за {c['back'] * 1e6:.1f} мкс" + ("" if passed else " — **не годится**")))
    return {"name": "Канал CH0 AFE: отключённая линия (Hi-Z, разряд)", "passed": ok,
            "limit": f"по правилу прошивки размах OUT ≤ {MAX_PP * 1e3:g} мВ не позже чем через {MAX_SETTLE * 1e3:g} мс; первые строки — справка, без правила", "rows": rows}
