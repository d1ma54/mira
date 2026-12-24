"""Averaged small-signal models of the +18 V and -18 V converters of the Power card.

Values are read from the schematic (kicad2spice.load), constants of the ICs are from the datasheets:
TPS54560B (gm 350 uS, 17 A/V, COMP bandwidth), TPS552882 (gm 190 uS, 0.055 ohm, equations 19-26).
What the datasheets do not give is swept: capacitance of the ceramics under bias, ESR of the electrolytic,
damping of the inner current loop (slope compensation), load on the slot side.
"""
import itertools
from dataclasses import dataclass

import numpy as np

import kicad2spice as k2s

SCH = "hardware/Power/MIRA_Power.kicad_sch"
FS = 400e3
F = np.logspace(1.5, 5.25, 3000)
S = 2j * np.pi * F


def par(*z):
    return 1 / sum(1 / x for x in z)


@dataclass
class Rail:
    """One converter: caps before the filter, the filter, caps after it, compensation."""
    name: str
    vout: float
    vref: float
    rtop: float
    rbot: float
    gm: float          # error amplifier, S
    gps: float         # COMP voltage -> inductor current, A/V
    ro: float          # output resistance of the error amplifier
    rc: float
    cc: float
    cp: float
    ind: float
    ncer: int          # 10u 50V ceramics before the filter
    lf: float          # filter inductor
    ncer2: int         # 10u 50V ceramics after it
    inverting: bool
    rdamp: float = 0.0   # electrolytic after the filter: number of parts


def rails():
    """Find the parts by their connections, so that renumbering the schematic does not matter."""
    c = k2s.load(SCH)
    val = lambda r: k2s.parse_value(c[r].value)[0]
    on = lambda net, kind: sorted(r for r, x in c.items() if r.rstrip("0123456789") == kind and net in x.pins.values())
    other = lambda r, net: next(n for n in c[r].pins.values() if n != net)

    def one(lst, what):
        assert len(lst) == 1, (what, lst)
        return lst[0]

    def build(name, ic, fb, comp, vout_net, ret, slot, inverting, ind, **ics):
        u = next(x for x in c.values() if x.part == ic)
        nfb, nc = u.pins[fb], u.pins[comp]
        rt = one([r for r in on(nfb, "R") if other(r, nfb) == vout_net], "top"); rb = one([r for r in on(nfb, "R") if r != rt], "bottom")
        rc = one(on(nc, "R"), "Rc"); cp = one(on(nc, "C"), "Cp"); cc = one(on(other(rc, nc), "C"), "Cc")
        # power node -> (optional shunt) -> filter inductor -> slot rail
        lf = one(on(slot, "L"), "filter"); node = other(lf, slot)
        caps = lambda net: [r for r in on(net, "C") if "GND" in c[r].pins.values()]
        a = caps(ret if inverting else vout_net)
        if node != (ret if inverting else vout_net):
            a += caps(node)
        b = caps(slot)
        cer = lambda l: sum("10u" in c[r].value for r in l)
        assert sum("100u" in c[r].value and "poly" in c[r].value for r in a) == 1, "low-ESR capacitor before the filter"
        return Rail(name, 18, rtop=val(rt), rbot=val(rb), rc=val(rc), cc=val(cc), cp=val(cp), ind=val(one(on(u.pins[ind], "L"), "L")), ncer=cer(a),
                    lf=val(lf), ncer2=cer(b), inverting=inverting, rdamp=sum("100u" in c[r].value and "poly" not in c[r].value for r in b), **ics)

    u1 = next(x for x in c.values() if x.part == "TPS552882"); u2 = next(x for x in c.values() if x.part == "TPS54560")
    p = build("+18 В", "TPS552882", "14", "18", u1.pins["11"], "GND", "+18V", False, "21", vref=1.2, gm=190e-6, gps=1 / 0.055, ro=20e6)
    n = build("−18 В", "TPS54560", "5", "6", "GND", u2.pins["7"], "-18V", True, "8", vref=0.8, gm=350e-6, gps=17.0, ro=10000 / 350e-6)
    return p, n


def cap(c, esr):
    return esr + 1 / (S * c)


def loop(r, vin, io, ccer=6.0e-6, esr=0.03, esrd=0.6, cload=0.0, q=0.7, dcr=0.018, bulk=1, slot_l=10e-9):
    """Loop gain T and closed-loop output impedance at the slot. cload: ceramic capacitance on the AFE cards."""
    # network: node A (converter output), filter, node B (slot side)
    za = par(cap(r.ncer * ccer, 0.003 / r.ncer), cap(bulk * 100e-6, esr / bulk))
    zb = cap(r.ncer2 * ccer, 0.003 / max(r.ncer2, 1))
    if r.rdamp:
        zb = par(zb, cap(r.rdamp * 100e-6, esrd / r.rdamp))
    if cload:
        zb = par(zb, S * slot_l + cap(cload, 0.004) + 0.003)
    rl = r.vout / io
    zf = dcr + S * r.lf
    if r.inverting:
        d = r.vout / (r.vout + vin); k = 1 - d
        rhp = rl * k * k / (r.ind * d)
        za = par(za, rl / d + 0 * S)
    elif vin < r.vout:
        d = 1 - vin / r.vout; k = 1 - d
        rhp = rl * k * k / r.ind
        za = par(za, rl + 0 * S)
    else:
        d = r.vout / vin; k = 1.0; rhp = np.inf
    zout = par(za, zf + zb)
    w = np.pi * FS
    fh = 1 / (1 + S / (q * w) + (S / w) ** 2)
    plant = r.gps * k * (1 - S / rhp) * fh * zout
    zc = par(r.rc + 1 / (S * r.cc), 1 / (S * r.cp), r.ro + 0 * S)
    beta = r.rbot / (r.rtop + r.rbot)
    T = plant * r.gm * zc * beta
    h = zb / (zb + zf)                             # node A -> slot
    zcl = par(zb, zf + za) - zout * h * h * T / (1 + T)
    return T, zcl


def margins(T):
    """Crossover, phase margin (worst over all crossings), gain margin, distance to -1."""
    m, ph = np.abs(T), np.unwrap(np.angle(T))
    x = np.where((m[:-1] >= 1) & (m[1:] < 1) | (m[:-1] < 1) & (m[1:] >= 1))[0]
    if not len(x):
        return 0, 180, 99, 1
    pm = min(180 + np.degrees(ph[i]) for i in x)
    y = np.where((ph[:-1] > -np.pi) & (ph[1:] <= -np.pi))[0]
    gm = min((-20 * np.log10(m[i]) for i in y), default=99)
    return F[x[-1]], pm, gm, np.min(np.abs(1 + T))


SWEEP = dict(vin=(18, 24, 30), cload=(0, 40e-6, 80e-6, 160e-6), io=(0.05, 0.3, 1.2), ccer=(4.5e-6, 8e-6), esr=(0.015, 0.06), esrd=(0.25, 0.6, 1.2), q=(0.35, 0.7, 1.3))


def worst(r):
    out = []
    for combo in itertools.product(*SWEEP.values()):
        T, z = loop(r, **dict(zip(SWEEP, combo)))
        out.append((*margins(T), np.abs(z).max()))
    o = np.array(out)
    return dict(fmin=o[:, 0].min(), fmax=o[:, 0].max(), pm=o[:, 1].min(), gm=o[:, 2].min(), dist=o[:, 3].min(), z=o[:, 4].max(), n=len(o))


def ripple_p18(r, vin, cload, io=1.2, ccer=5.5e-6, esr=0.03, esrd=0.6):
    """Peak-to-peak ripple of +18 V before the filter and at the slot, from the current into the output capacitors.
    Buck: inductor triangle at 400 kHz. Input close to 18 V: every second period is a boost one, so the output
    current is cut to zero for a part of a 200 kHz period (assumed 10 %, above the 145 ns minimum)."""
    n = 4096
    if vin > r.vout * 1.1:
        fs, d = FS, r.vout / vin
        di = (vin - r.vout) * d / (r.ind * fs); x = np.arange(n) / n
        i = np.where(x < d, x / d - 0.5, 0.5 - (x - d) / (1 - d)) * di
    else:
        fs, d = FS / 2, 0.10
        x = np.arange(n) / n; i = np.where(x < d, 0.0, io / (1 - d))
        i = np.real(np.fft.ifft(np.fft.fft(i) * np.fft.fft(np.r_[np.ones(16) / 16, np.zeros(n - 16)])))     # 20 ns edges
    I = np.fft.rfft(i - i.mean()); f = np.arange(len(I)) * fs; f[0] = 1.0; s = 2j * np.pi * f
    c = lambda cc, e: e + 1 / (s * cc) + s * 1e-9
    za = 1 / (1 / c(r.ncer * ccer, 0.003 / r.ncer) + 1 / c(100e-6, esr))
    zb = 1 / (1 / c(r.ncer2 * ccer, 0.003 / r.ncer2) + (1 / c(100e-6, esrd) if r.rdamp else 0) + (1 / (c(cload, 0.004) + 0.003 + s * 10e-9) if cload else 0))
    zf = 0.018 + s * r.lf
    va = I / (1 / za + 1 / (zf + zb)); va[0] = 0; vb = va * zb / (zf + zb)
    return np.ptp(np.fft.irfft(va, n)), np.ptp(np.fft.irfft(vb, n))
