"""AFE: DC accuracy of channel CH0 on each current range, the whole channel sheet from the schematic.

DAC code -> TP2582 scaling -> VSET -> OPA197 channel amplifier -> range resistor on TMUX6111 -> F ->
TMUX6112 -> line -> cell resistor. The current is read the way the card reads it: the difference
amplifier output FAST_A0 = V(OUT) - V(FB) divided by the range resistance (R + Ron) || 200 MOhm.
Switch Ron is taken as known (it is calibrated). Leakage of the switches is included.
"""
import kicad2spice as k2s
import spice

SCH = "hardware/AFE/MIRA_AFE.kicad_sch"
SHEET = "/Channels/CH0/"
RON_RANGE = 125.0         # SW_TMUX6111 model (range switch since AFE 0.4.33)
R4 = 200e6
# range: (resistor, cell, target V, sim time, step, error limit)
CASES = {
    1: (1e3, 1e3, 2.5, 60e-6, 50e-9, 1e-4),
    2: (20e3, 100e3, 2.5, 300e-6, 200e-9, 2e-4),
    3: (2e6, 10e6, 2.5, 6e-3, 5e-6, 5e-4),
    4: (None, 1e9, 2.5, 0.6, 100e-6, None),
}
FULL = {1: "5 мА", 2: "50 мкА", 3: "500 нА", 4: "5 нА"}
SLOW = ()                 # with uic the 5 nA range takes ~1 s; keep the switch for future long cases


def rset():
    """FSADJ resistor of the channel DAC, read from the schematic."""
    return k2s.parse_value(k2s.load(SCH)["R701"].value)[0]


def vset_of(code):
    """VSET for a DAC code: nodal solution of the TP2582 stage with the 10k inputs loading the 499 ohm."""
    nl = k2s.load(SCH)
    val = lambda ref: k2s.parse_value(nl[ref].value)[0]
    rl_a, rl_b, ri_a, rg_a, ri_b, rf = (val(r) for r in ("R702", "R703", "R706", "R707", "R704", "R705"))
    ifs = 32 * 1.2 / rset()
    ia, ib = ifs * code / 16384, ifs * (16384 - code) / 16384
    vp = ia * (1 / (1 / rl_a + 1 / (ri_a + rg_a))) * rg_a / (ri_a + rg_a)   # non-inverting input
    # IB node and inverting node (= vp): ib = vb/rl_b + (vb - vp)/ri_b, (vb - vp)/ri_b = (vp - vset)/rf
    vb = (ib + vp / ri_b) / (1 / rl_b + 1 / ri_b)
    return vp - (vb - vp) / ri_b * rf


def code_for(v):
    lo, hi = 0, 16383
    while lo < hi:                                  # VSET rises with the code
        mid = (lo + hi) // 2
        lo, hi = (mid + 1, hi) if vset_of(mid) < v else (lo, mid)
    return lo


def deck(rng, rcell, vset, t, step, vary=None, code=None):
    code = code_for(vset) if code is None else code
    f = k2s.fragment(k2s.load(SCH), sheet=SHEET, params={"U701": {"code": code}}, vary=vary)
    sw = [f"VR{k} RNG{k}_0 0 {0 if k == rng else 3.3}" for k in (1, 2, 3)]   # TMUX6111: ON with logic 0; range 4 = all open
    reff = R4 if rng == 4 else 1 / (1 / (CASES[rng][0] + RON_RANGE) + 1 / R4)
    return f, "\n".join([
        f"* AFE CH0 DC, range {rng} (generated from the schematic)", k2s.includes(f.libs),
        "VCC P15V 0 PWL(0 0 5u 15)", "VEE N15V 0 PWL(0 0 5u -15)", "V5 P5V 0 5", "V33 P3_3VA 0 3.3",
        "VCONN CONN0 0 PWL(0 0 6u 0 7u 3.3)", "VBLEED BLEED0 0 0", *sw,
        f.text, f"RCELL LINE0 0 {rcell}", "CLINE LINE0 0 30p",
        ".options rshunt=1e14", f".tran {step} {t} uic",          # uic: the TI model has no DC operating point from zero supplies
        ".control", "run",
        f"let n = length(time) - 1", f"let il = v(LINE0)[n] / {rcell}", f"let im = v(FAST_A0)[n] / {reff!r}",
        "let vl = v(LINE0)[n]", "let vs = v(VSET)[n]",
        "echo RESULT il $&il", "echo RESULT im $&im", "echo RESULT vl $&vl", "echo RESULT vs $&vs",
        ".endc", ".end"])


def run(slow=False):
    rows, ok, skipped = [], True, set()
    for rng, (r, rcell, v, t, step, lim) in CASES.items():
        if rng in SLOW and not slow:
            rows.append((f"Предел {FULL[rng]}", "не считался", "долгий расчёт: run.py --slow"))
            continue
        f, text = deck(rng, rcell, v, t, step)
        skipped |= set(f.skipped)
        res = spice.run(f"afe_ch0_dc_{rng}", text)
        err = (res["im"] - res["il"]) / res["il"]
        passed = lim is None or abs(err) <= lim
        ok &= passed
        rows.append((f"Предел {FULL[rng]}: ячейка {rcell:.0e} Ом, {res['il']:.4g} А",
                     f"{err * 100:+.4f} %", f"линия {res['vl']:.4f} В; норма ±{lim * 100:g} %" if lim else
                     f"линия {res['vl']:.4f} В; утечки вычитает калибровка, разница {res['im'] - res['il']:.3g} А"))
    rows.append(("Без модели", "; ".join(sorted(skipped)) or "—", ""))
    return {"name": "Канал CH0 AFE: точность по постоянному току", "passed": ok,
            "limit": "ошибка тока при известном Ron: 0,01 % (5 мА), 0,02 % (50 мкА), 0,05 % (500 нА)", "rows": rows}
