"""AFE: stability of the ±15 V regulators with the ceramics of the channels, and of the 1.1 V converter.

-15 V: transistor model of the LM337-N drawn from the block diagram of its datasheet (SNVS778F, 6.2), generic
bipolar process, unknowns swept; the model is first held against figure 5-10. +15 V: the measured output impedance
of an LM317 (SLVS044, figure 6-21) as a one-pole inductance: the drawing of the LM317M gives no usable model.
1.1 V: every compensation that keeps the L/C combinations TI lists as proven (SLVSDG1C, table 4) is applied to our capacitors.
Which capacitor stands on which side of R123 / R133 is read from the schematic.
"""
import itertools
import re
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from numpy.polynomial import polynomial as Po

import kicad2spice as k2s
import spice

SCH = "hardware/AFE/MIRA_AFE.kicad_sch"
PM, ZETA, TOL = 45, 0.35, 1.6
BIAS = {"10u 50V": 0.62, "100n": 0.70, "1u 25V": 0.35}      # share of the capacitance left at 15 V (estimate, swept below)
PROC = {"основной": dict(ip=10e-6), "больше ток входа": {}, "малое усиление": dict(ip=10e-6, bq=60),
        "медленные p-n-p": dict(ip=10e-6, tfp=60e-9), "вдвое медленнее выход": dict(ip=10e-6, tfq=4e-9)}
SLOW = {"вчетверо медленнее выход": dict(ip=10e-6, tfq=8e-9)}  # beyond what figure 5-10 allows; must only stay stable
SCALE, LOAD = [(.8, .8), (1.3, 1.3), (.8, 1.3)], (.02, .09, .18)


def lm337(p):
    p = {**dict(ip=20e-6, bq=100, tfp=30e-9, tfq=2e-9), **p}
    return f""".model N NPN(IS=2e-16 BF=150 VAF=100 CJE=1p CJC=.6p CJS=1.5p TF=.4n RB=200 RC=50)
.model P PNP(IS=1e-15 BF=40 VAF=60 CJE=.6p CJC=1p TF={p['tfp']} RB=150 IKF=300u)
.model N25 NPN(IS=4e-15 BF={p['bq']} VAF=80 CJE=8p CJC=4p TF={p['tfq']} RB=20 RC=5 IKF=.1)
.model N26 NPN(IS=2e-13 BF={p['bq']} VAF=80 CJE=60p CJC=30p TF={p['tfq']} RB=1 RC=.2 IKF=3)
.model D D(IS=1e-15)
.subckt LM337 vin adj out y yy
R3 adj a 60
R1 a b1 2k
Q1 a b1 e1 N
Q3 c3 bb e1 P
Q3b bb bb e1 P
R2 a b2 2k
Q2 a b2 e2 N 10
Q4 c4 bb e2 P
Q4b bb bb e2 P
R4 b2 e5 20k
Q5 x out e5 P
C1 b2 x 15p
R9 c4 r9 5k
C2 r9 x 15p
Q8 c3 c3 t N
Q9 c4 c3 t N
Q10 x c4 t N
D3 out t D
I27 t vin 200u
I28 bb vin {p['ip']}
R10 x b11 2k
C3 out r11 25p
R11 r11 b11 800
Q11 out b11 e11 N 2
I30 e11 vin 200u
R12 out e12 220
Q12 y e11 e12 P 4
I29 y vin 50u
R27 yy b25 100
R26 y y1 12k
Q24 y1 y1 vin N
Q25 out b25 e25 N25
R29 e25 s 250
Q26 out e25 s N26
R36 s vin .24
.ends
"""


def rail(c, reg, pin, rail_net):
    """series resistor and the capacitors on both sides: [(C, R, L)] near the regulator, on the plane"""
    out = c[reg].pins[pin]; val = lambda r: k2s.parse_value(re.split(r"[ Rr](?=\s|\d*%|$)", c[r].value)[0])[0]
    eff = lambda r: val(r) * BIAS[c[r].value]
    rs = [r for r, x in c.items() if r[0] == "R" and set(x.pins.values()) == {out, rail_net}] if out != rail_net else []
    def side(net):
        big, small = [], []
        for r, x in c.items():
            if net not in x.pins.values():
                continue
            o = next(iter(set(x.pins.values()) - {net}), None)
            if r[0] == "C" and o == "GND":
                (small if x.value == "100n" else big).append((eff(r), .011, 3e-9))
            elif r[0] == "R" and o not in (out, rail_net):        # damper: resistor in series with a capacitor to ground
                big += [(eff(q), val(r), 4e-9) for q, y in c.items() if q[0] == "C" and set(y.pins.values()) == {o, "GND"} and y.value == "10u 50V"]
        n = len(small)
        return big, ([(sum(x[0] for x in small), .03 / n + .015 * (n > 9), 2e-9)] if n else [])
    return (val(rs[0]) if rs else 0.0), side(out), (side(rail_net) if rs else ([], []))


def scaled(s, a, b): return [(x * a, r, l) for x, r, l in s[0]] + [(x * b, r, l) for x, r, l in s[1]]


def loop(job):
    """worst phase margin over the crossovers, Middlebrook at the base of the output pair; margin=None: |Zout| at 10k, 100k, 1M"""
    name, proc, rs, near, far, il, cadj, r1, r2, vin = job
    net = f"R1x out adj {r1}\nR2x adj 0 {r2}\nCa adj ca {cadj}\nRa ca 0 10m\nLs out se 2n\nRs se pl {max(rs, 1e-4)}\n"
    for k, (n, (cc, rr, ll)) in enumerate([("out", x) for x in near] + [("pl", x) for x in far]):
        net += f"L{k} {n} n{k}a {ll}\nRc{k} n{k}a n{k}b {rr}\nC{k} n{k}b 0 {cc}\n"
    base = f"* {name}\n.options gmin=1e-13 reltol=1e-4\n{lm337(proc)}V1 v0 0 {-vin}\nRi v0 vin .02\nCi vin ci 15u\nRci ci 0 5m\nX1 vin adj out y yy LM337\n{net}.nodeset v(out)={-1.25 * (1 + r2 / r1)}\n"
    F = [1e3 * 10 ** (k / 40) for k in range(161)]
    def ac(tag, extra, vecs):
        d = base + extra + "\n.control\nop\nac dec 40 1k 10meg\n" + "".join(f"let {n}r = real({e})\nlet {n}i = imag({e})\n" for n, e in vecs)
        d += f"let i = 0\ndowhile i < length(frequency)\n" + "".join(f"let q = {n}{c}[i]\necho RESULT {n}{c}_$&i $&q\n" for n, _ in vecs for c in "ri") + "let i = i + 1\nend\nquit\n.endc\n.end\n"
        r = spice.run(f"{name}_{tag}", d); m = sum(k.startswith(vecs[0][0] + "r_") for k in r)
        return [np.array([r[f"{n}r_{i}"] + 1j * r[f"{n}i_{i}"] for i in range(m)]) for n, _ in vecs]
    if il < 0:
        z, = ac("z", f"IL 0 out dc {-il} ac 1\nVp y yy 0\n", [("z", "v(out)")])
        return [abs(z[k]) for k in (40, 80, 120)]
    v1, = ac("v", f"IL 0 out dc {il}\nVp y yy dc 0 ac 1\nIp 0 y dc 0 ac 0\n", [("v", "v(yy)")])
    i2, = ac("i", f"IL 0 out dc {il}\nVp y yy dc 0 ac 0\nIp 0 y dc 0 ac 1\n", [("i", "i(Vp)")])
    tv, ti = -(v1 + 1) / v1, (1 - i2) / i2
    t = (tv * ti - 1) / (tv + ti + 2); m = abs(t); ph = np.degrees(np.unwrap(np.angle(t)))
    k = np.where((m[:-1] > 1) & (m[1:] <= 1))[0]
    g = [(((ph[j] + (ph[j + 1] - ph[j]) * np.log(m[j]) / np.log(m[j] / m[j + 1])) + 360) % 360 - 180, F[j]) for j in k]
    return min(g)


def damping(L, r0, fp, rs, near, far):
    """smallest damping of the poles below 400 kHz: regulator = r0 + sL / (1 + s/wp), board = passive"""
    add = lambda a, b: (Po.polyadd(Po.polymul(a[0], b[1]), Po.polymul(b[0], a[1])), Po.polymul(a[1], b[1])); inv = lambda a: (a[1], a[0])
    def par(zs):
        y = inv(zs[0])
        for z in zs[1:]:
            y = add(y, inv(z))
        return inv(y)
    cap = lambda c, r, l: ([1, r * c, l * c], [0, c]); w = 2 * np.pi * fp
    b = [cap(*x) for x in near] + ([add(([rs, 2e-9], [1.0]), par([cap(*x) for x in far]))] if far else [])
    q = Po.polyroots(np.trim_zeros(add(([r0, L + r0 / w], [1, 1 / w]), par(b))[0], "b")); a = abs(q)
    q = q[(a > 2e4) & (a < 2 * np.pi * 4e5) & (abs(q.imag) > 1e3)]
    return float(min(-q.real / abs(q))) if len(q) else 1.0


def core(cout, vout, ctab=((1.1, 44), (1.2, 22), (1.2, 44), (1.8, 10), (1.8, 22), (1.8, 44), (3.3, 10), (3.3, 22), (3.3, 44))):
    """1.1 V: (worst margin of our capacitors, worst margin of the proven table) over the compensations that keep the table at 35 degrees"""
    f = np.logspace(3, 6, 900); s = 2j * np.pi * f; cap = lambda c, r, l: r + s * l + 1 / (s * c)
    ours = [1 / (1 / cap(cout[0] * k, .003, 1e-9) + 1 / (r + s * l + cap(cout[1] * k, .004, .5e-9)) + 1 / (vout / i)) for k in (.5, 1, 1.2) for r in (.002, .01) for l in (1e-9, 8e-9) for i in (.05, .5)]
    tab = [(v, 1 / (1 / cap(c * k * 1e-6, .003, 1e-9) + .5 / v)) for v, c in ctab for k in (.5, 1.2)]
    def pm(z, v, h):
        t = .6 / v * h * z; m = abs(t); k = np.where((m[:-1] > 1) & (m[1:] <= 1))[0]
        return min(180 + np.degrees(np.unwrap(np.angle(t)))[k]) if len(k) else 0
    best = []
    for K, fz, fp in itertools.product(np.logspace(5, 8.3, 34), np.logspace(3.3, 5.3, 13), (1.5e5, 2.5e5, 4e5, 7e5)):
        h = K * (1 + s / (2 * np.pi * fz)) / s / (1 + s / (2 * np.pi * fp)) * np.exp(-s * .3e-6)
        t = min(pm(z, v, h) for v, z in tab)
        if t >= 35:
            best.append((min(pm(z, vout, h) for z in ours), t))
    return min(b[0] for b in best), min(b[1] for b in best)


def run():
    c = k2s.load(SCH); val = lambda r: k2s.parse_value(c[r].value)[0]
    n, p = rail(c, "U107", "3", "-15V"), rail(c, "U106", "2", "+15V")
    flat = lambda s, a, b: (scaled(s[1], a, b), scaled(s[2], a, b))
    J = [(f"afe_n15_{k}", {**PROC, **SLOW}[q], n[0], *flat(n, a, b), i, 1e-6 * BIAS["1u 25V"], 240, 2610, 18)
         for k, (q, (a, b), i) in enumerate(itertools.product([*PROC, *SLOW], SCALE, LOAD))]
    near, far = flat(n, 1, 1); bare = near + far                       # reference: the same parts without the resistor
    R = [(f"afe_n15_ref{k}", PROC[q], 0, bare, [], i, 1e-6 * BIAS["1u 25V"], 240, 2610, 18) for k, (q, i) in enumerate(itertools.product(PROC, LOAD))]
    M = [("afe_n15_fig", PROC["основной"], 0, [(1e-6, .5, 5e-9)], [], -.5, 10e-6, 120, 840, 15)]
    with ThreadPoolExecutor(6) as ex:
        z = ex.submit(core, *core_caps(c)); res = list(ex.map(loop, J + R + M)); cpm, tab = z.result()
    slow = len(SLOW) * len(SCALE) * len(LOAD); good, weak, ref, fig = res[:len(J) - slow], res[len(J) - slow:len(J)], res[len(J):-1], res[-1]
    want = (.016, .1, 1.05); off = max(max(a / b, b / a) for a, b in zip(fig[1:], want[1:]))
    grid = list(itertools.product((.32e-6, .6e-6, 1.2e-6), (.003, .01), (4e5, 7e5, 1.5e6), SCALE))
    zp = min(damping(L, r0, fp, p[0], *flat(p, a, b)) for L, r0, fp, (a, b) in grid); z0 = min(damping(L, r0, fp, 0, sum(flat(p, a, b), []), []) for L, r0, fp, (a, b) in grid)
    g, w, b = min(good), min(weak), (min(ref), max(ref))
    ok = g[0] >= PM and w[0] > 10 and off <= TOL and zp >= ZETA and cpm >= tab
    return {"name": "AFE: устойчивость ±15 и 1,1 В", "passed": bool(ok), "rows": [
        ("−15 В: запас по фазе, худший", f"{g[0]:.0f}°", f"R133 = {n[0]:g} Ом; срез {g[1] / 1e3:.0f} кГц; {len(good)} сочетаний микросхемы, конденсаторов и нагрузки"),
        ("−15 В: то же с очень медленной микросхемой", f"{w[0]:.0f}°", "норма: не меньше 10°, такой экземпляр уже не похож на график из описания"),
        ("−15 В без R133, для справки", f"от {b[0][0]:.0f} до {b[1][0]:.0f}°", "те же детали, резистор замкнут"),
        ("Модель LM337 против графика 5-10", f"{fig[1]:.2f} и {fig[2]:.2f} Ом", f"на 100 кГц и 1 МГц, в описании {want[1]:g} и {want[2]:g}; расхождение до {TOL:g} раза допустимо"),
        ("+15 В: затухание, худшее", f"{zp:.2f}", f"R123 = {p[0]:g} Ом; без него {z0:.2f}. По измеренному сопротивлению LM317, не транзисторная модель"),
        ("1,1 В: запас по фазе, худший", f"{cpm:.0f}°", f"худшее из проверенных TI сочетаний при тех же допущениях: {tab:.0f}°")],
        "limit": f"−15 В: запас ≥ {PM}°; +15 В: затухание ≥ {ZETA}; 1,1 В: не хуже таблицы 4 описания TLV62569"}


def core_caps(c):
    v = [k2s.parse_value(x.value)[0] for r, x in c.items() if r[0] == "C" and set(x.pins.values()) == {"+1V1", "GND"}]
    return (sum(x for x in v if x > 15e-6), sum(x for x in v if x < 15e-6)), 1.1
