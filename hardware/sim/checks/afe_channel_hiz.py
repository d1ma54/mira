"""AFE: channel CH0 with the line disconnected (CONN = 0: the Hi-Z and discharge states).

While the line is disconnected the amplifier sees its own output only through R712 (10 MOhm). R712 and the
input capacitance of the SENSE node delay the feedback; C725 (0.5 pF across R712, since 30.12.2026) corrects it.
The check runs the real sequence: line at 1 V, disconnect, reconnect.
  - as drawn, every range left as it was, and all ranges on at once (the state of the registers after power-up):
    OUT has to settle and the line has to come back to 1 V after the reconnect;
  - the same with C725 at half value and with larger stray capacitance on SENSE and F: margin;
  - without C725, for information: OUT swings almost from rail to rail (this is how it was found on 25.12.2026).
"""
from concurrent.futures import ThreadPoolExecutor

import afe_channel_dc as ch
import kicad2spice as k2s
import spice

SIMPLE = {"OPA197xDBV": "OPA197_SIMPLE"}     # the TI model does not converge with 200 MOhm, see afe_channel_step
RCELL = {0: 500.0, 1: 500.0, 2: 50e3, 3: 5e6, 4: 500e6}
NET = []
T_OFF, T_ON, T_END = 0.6e-3, 5.6e-3, 6.6e-3
C_SENSE, C_F = 2e-12, 3e-12                  # stray capacitance of the two nodes to ground (estimate)
MAX_PP, MAX_SETTLE = 10e-3, 1e-3             # OUT: swing at the end, V, and settling time, s


def deck(rng, case, name):
    f = k2s.fragment(NET[0], sheet=ch.SHEET, models=SIMPLE, params={"U701": {"code": ch.code_for(1.0)}})
    text, k = f.text.splitlines(), 1
    c725 = [i for i, x in enumerate(text) if x.upper().startswith("CC725 ") or x.upper().startswith("C725 ")]
    assert len(c725) == 1, "C725 not found in the netlist"
    if case == "without": text.pop(c725[0])
    if case == "margin":
        w = text[c725[0]].split(); text[c725[0]] = " ".join([*w[:3], "0.25p"]); k = 2
    pwl = lambda a, b: f"PWL(0 {a} {T_OFF} {a} {T_OFF + 2e-8:.9g} {b} {T_ON} {b} {T_ON + 2e-8:.9g} {a})"
    sw = [f"VR{n} RNG{n}_0 0 {0 if n == rng or rng == 0 else 3.3}" for n in (1, 2, 3)]   # TMUX6111: ON with logic 0
    out = k2s.BUILD / f"{name}.dat"
    return "\n".join([
        f"* AFE CH0 disconnected line, range {rng}, {case}", k2s.includes(f.libs),
        "VCC P15V 0 PWL(0 0 5u 15)", "VEE N15V 0 PWL(0 0 5u -15)", "V5 P5V 0 5", "V33 P3_3VA 0 3.3",
        f"VCONN CONN0 0 {pwl(3.3, 0)}", "VBLEED BLEED0 0 0", *sw, *text,
        f"CPS SENSE 0 {k * C_SENSE}", f"CPF F 0 {k * C_F}", "CLINE LINE0 0 30p", f"RCELL LINE0 0 {RCELL[rng]}",
        ".options rshunt=1e14", f".tran 200n {T_END} 0.5m 200n uic",
        ".control", "run", f"wrdata {out} v(OUT) v(LINE0)", "echo RESULT done 1", ".endc", ".end"]), out


def one(job):
    rng, case = job
    name = f"afe_hiz_{rng}_{case}"
    text, out = deck(rng, case, name)
    spice.run(name, text, timeout=300)
    pts = [[float(x) for x in line.split()] for line in open(out) if line.strip()]
    off = [(t, v) for t, v, *_ in pts if T_OFF < t < T_ON]
    tail = [v for t, v in off if t > T_ON - 0.3e-3]
    pp, mean = max(tail) - min(tail), sum(tail) / len(tail)
    cross = sum((a - mean) * (b - mean) < 0 for a, b in zip(tail, tail[1:]))
    far = [t for t, v in off if abs(v - mean) > MAX_PP]
    back = [(p[0], p[3]) for p in pts if p[0] > T_ON]
    vf = back[-1][1]
    late = [t for t, v in back if abs(v - vf) > 0.01]
    return {"pp": pp, "f": cross / 2 / 0.3e-3, "settle": far[-1] - T_OFF if far else 0.0,
            "line": vf, "back": late[-1] - T_ON if late else 0.0}


def run():
    NET[:] = [k2s.load(ch.SCH)]
    names = {0: "все пределы сразу (регистры после включения питания)"} | {k: f"предел {ch.FULL[k]}" for k in (1, 2, 3)} | {4: f"предел {ch.FULL[4]}"}
    jobs = [(k, "drawn") for k in names] + [(k, "margin") for k in (0, 1, 2, 3)] + [(k, "without") for k in (0, 1, 2, 3)]
    with ThreadPoolExecutor(max_workers=6) as ex:
        res = dict(zip(jobs, ex.map(one, jobs)))
    rows, ok = [], True
    good = lambda r: r["pp"] <= MAX_PP and r["settle"] <= MAX_SETTLE and abs(r["line"] - 1.0) < 0.01
    for k, n in names.items():
        a = res[k, "drawn"]; ok &= good(a)
        rows.append((f"Линия отключена, {n}", f"OUT успокаивается за {a['settle'] * 1e6:.0f} мкс, размах в конце {a['pp'] * 1e3:.2f} мВ",
                     f"после возврата линия {a['line']:.3f} В, до 10 мВ за {a['back'] * 1e6:.1f} мкс" + ("" if good(a) else " — **не годится**")))
    m = [res[k, "margin"] for k in (0, 1, 2, 3)]; ok &= all(map(good, m))
    rows.append(("Запас: C725 0,25 пФ, паразитные ёмкости SENSE и F вдвое больше", f"худшее успокоение {max(r['settle'] for r in m) * 1e6:.0f} мкс, размах {max(r['pp'] for r in m) * 1e3:.2f} мВ", "" if all(map(good, m)) else "**не годится**"))
    w = [res[k, "without"] for k in (0, 1, 2, 3)]
    rows.append(("Справка: без C725", "размах OUT " + " / ".join(f"{r['pp']:.1f}" for r in w) + " В", "все пределы сразу / 5 мА / 50 мкА / 500 нА; так было до 30.12.2026"))
    return {"name": "Канал CH0 AFE: отключённая линия (Hi-Z, разряд)", "passed": ok,
            "limit": f"размах OUT ≤ {MAX_PP * 1e3:g} мВ не позже чем через {MAX_SETTLE * 1e3:g} мс, линия возвращается к 1 В ± 10 мВ", "rows": rows}
