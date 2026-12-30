"""Stability of the two reference lines of the oscilloscope (31.12.2026).

Each half of the card has one line for 0.9 V and one for 0.8313 V. A line feeds one input of eight TPH2502 and is up to 82 mm long.
Above 100 MHz the amplifier lags, and its input capacitance looks like a negative resistance: the input gives energy to the line. A line closed only by a capacitor at one end
does not take this energy, and it can ring by itself. The check takes the real copper from the board, cuts it into short L-C pieces, puts the linear model of the amplifiers on it
and finds the natural frequencies of the whole net: a frequency with a negative damping grows.

Linear model of TPH2502: gain-bandwidth 132 MHz, second pole 700 MHz, output 30 Ohm, 2.7 pF between the inputs, 1 pF to ground (fitted to the curves of the data sheet, page 5).
The gain at 2.8 V and the input capacitance have no guaranteed limits, so nine sets of values are calculated.
"""
import collections
import heapq
import json
import math
import os
import subprocess
import sys
from multiprocessing import Pool
from pathlib import Path

BOARD = Path(__file__).resolve().parents[2] / "AFE" / "MIRA_AFE.kicad_pcb"
LC = {"F.Cu": (.50, .070), "B.Cu": (.50, .070), "In1.Cu": (.41, .115), "In6.Cu": (.41, .115), "In3.Cu": (.33, .15), "In4.Cu": (.33, .15)}     # nH/mm, pF/mm
BASE = dict(gbw=132e6, p2=700e6, ro=30, cd=2.7e-12, cc=1e-12, lk=1, rk=1)
SETS = (("номинал", {}), ("усилитель быстрее на 30 %", dict(gbw=170e6)), ("то же, потери в меди вдвое меньше", dict(gbw=170e6, rk=.5)), ("индуктивность дорожек −20 %", dict(lk=.8)), ("индуктивность дорожек +20 %", dict(lk=1.2)),
        ("усилитель медленнее на 40 %", dict(gbw=80e6)), ("второй полюс 250 МГц", dict(p2=250e6)), ("ёмкость входов на землю 2 пФ", dict(cc=2e-12)), ("всё худшее сразу", dict(gbw=170e6, cc=2e-12, rk=.5, lk=1.2)))


def read_board():
    """copper of the four lines: pieces between the points where something meets, and the node of every pad"""
    import pcbnew
    b = pcbnew.LoadBoard(str(BOARD)); mm = lambda v: v / 1e6; pt = lambda v: (mm(v.x), mm(v.y)); out = {}
    for net in ("Net-(U403A-+)", "Net-(U403B-+)", "Net-(U503A-+)", "Net-(U503B-+)"):
        cu = [l for l in range(pcbnew.PCB_LAYER_ID_COUNT) if pcbnew.IsCopperLayer(l) and b.IsLayerEnabled(l)]; nodes, edges = [], []
        segs, vias = [], []
        for t in b.GetTracks():
            if t.GetNetname() != net:
                continue
            if t.Type() == pcbnew.PCB_VIA_T:
                ls = [b.GetLayerName(l) for l in cu if t.IsOnLayer(l)]; vias.append((pt(t.GetPosition()), ls, mm(t.GetWidth(b.GetLayerID(ls[0]))) / 2))
            else:
                segs.append((t.GetLayerName(), pt(t.GetStart()), pt(t.GetEnd()), mm(t.GetLength()), mm(t.GetWidth()), t.Type() == pcbnew.PCB_ARC_T))
        pads = [(p.GetParentFootprint().GetReference() + "." + p.GetNumber(), pt(p.GetPosition()), "F.Cu" if p.IsOnLayer(pcbnew.F_Cu) else "B.Cu", p) for p in b.GetPads() if p.GetNetname() == net and p.GetNumber()]

        def node(l, q):
            for i, (k, c) in enumerate(nodes):
                if k == l and math.dist(c, q) < .03:
                    return i
            nodes.append((l, q)); return len(nodes) - 1
        ends = collections.defaultdict(list)
        for l, s, e, *_ in segs:
            ends[l] += [s, e]
        for q, ls, _ in vias:
            for l in ls:
                ends[l].append(q)
        for _, q, l, _ in pads:
            ends[l].append(q)
        for l, s, e, length, w, arc in segs:
            d = math.dist(s, e); at = [(0, s), (1, e)]
            if not arc and d > .01:
                for q in ends[l]:
                    u = ((q[0] - s[0]) * (e[0] - s[0]) + (q[1] - s[1]) * (e[1] - s[1])) / d / d
                    if .001 < u < .999 and math.dist((s[0] + u * (e[0] - s[0]), s[1] + u * (e[1] - s[1])), q) < w / 2 + .02:
                        at.append((u, q))
            at.sort()
            for (u, a), (v, c) in zip(at, at[1:]):
                i, j = node(l, a), node(l, c)
                if i != j:
                    edges.append((i, j, l, max(length * (v - u), .02), w))
        for q, ls, r in vias:
            ids = [i for l in ls for i, (k, c) in enumerate(nodes) if k == l and math.dist(c, q) <= r + .02]
            for l in ls:                                                                              # a via in the middle of a pad: no track on that side
                if not any(nodes[i][0] == l for i in ids):
                    nodes.append((l, q)); ids.append(len(nodes) - 1)
            edges += [(ids[0], i, "via", .5, 0) for i in ids[1:]]
        P = {}
        for name, q, l, p in pads:
            ids = [i for i, (k, c) in enumerate(nodes) if k == l and (math.dist(c, q) < .08 or p.HitTest(pcbnew.VECTOR2I(int(c[0] * 1e6), int(c[1] * 1e6))))]
            assert ids, name
            P[name] = ids[0]; edges += [(ids[0], i, "via", .02, 0) for i in ids[1:]]
        out[net] = dict(E=edges, P=P)
    json.dump(out, sys.stdout)


class Net:
    """nodal equations G·x + C·dx/dt = 0"""
    def __init__(s):
        s.ix, s.g, s.c, s.aux = {}, [], [], 0

    def n(s, a):
        return -1 if a == 0 else s.ix.setdefault(a, len(s.ix))

    def put(s, l, a, b, v):
        i, j = s.n(a), s.n(b); l += [(p, q, x) for p, q, x in ((i, i, v), (j, j, v), (i, j, -v), (j, i, -v)) if p >= 0 and q >= 0]

    def R(s, a, b, r): s.put(s.g, a, b, 1 / r)
    def C(s, a, b, c): s.put(s.c, a, b, c)

    def RL(s, a, b, r, l):
        s.aux += 1; x = s.n(("i", s.aux)); i, j = s.n(a), s.n(b); s.g.append((x, x, -r)); s.c.append((x, x, -l))
        for k, v in ((i, 1.), (j, -1.)):
            if k >= 0:
                s.g += [(x, k, v), (k, x, v)]

    def gm(s, o, p, n, g):
        s.g += [(s.n(o), s.n(q), v) for q, v in ((p, -g), (n, g)) if q != 0]

    def worst(s):
        """the smallest damping between 5 and 900 MHz and its frequency"""
        import numpy as np
        N = len(s.ix); G, C = np.zeros((N, N)), np.zeros((N, N))
        for M, l in ((G, s.g), (C, s.c)):
            for i, j, v in l:
                M[i, j] += v
        e = np.linalg.eigvals(np.linalg.solve(G, C)); p = -1 / e[np.abs(e) > 1e-14]; f = np.abs(p) / 2 / np.pi; k = (p.imag > 0) & (f > 5e6) & (f < 900e6); z = -p.real[k] / np.abs(p[k]); i = int(np.argmin(z))
        return float(z[i]), float(f[k][i])


def amp(m, t, p, n, o, k):
    m.C(p, n, k["cd"]); m.C(p, 0, k["cc"]); m.C(n, 0, k["cc"]); x, y = (t, "x"), (t, "y")
    m.gm(x, p, n, 1e-3); m.R(x, 0, 3e8); m.C(x, 0, 1e-3 / (2 * math.pi * k["gbw"])); m.gm(y, x, 0, 1e-3); m.R(y, 0, 1e3); m.C(y, 0, 1 / (2 * math.pi * k["p2"] * 1e3)); m.gm(o, y, 0, 1 / k["ro"]); m.R(o, 0, k["ro"])


def line(m, t, tag, k):
    for e, (i, j, l, length, w) in enumerate(t["E"]):
        if l == "via":
            m.RL((tag, i), (tag, j), .01, (length * .6 + .01) * 1e-9); continue
        ln, cp = LC[l]; n = max(1, math.ceil(length / 6)); d = length / n; a = (tag, i); c = d * cp * 1e-12 / 2
        for q in range(n):
            z = (tag, j) if q == n - 1 else (tag, e, q); m.RL(a, z, d * .005 / w * k["rk"], d * ln * 1e-9 * k["lk"])
            for h in (a, z):
                m.C(h, 0, c); m.R(h, 0, 1 / (2 * math.pi * 250e6 * c * .02))
            a = z
    return lambda r: (tag, t["P"][r])


def half(T, h, k, damper):
    """eight channels of one half with both reference amplifiers"""
    m = Net(); a, b = line(m, T[f"Net-(U{h}03A-+)"], "A", k), line(m, T[f"Net-(U{h}03B-+)"], "B", k)
    m.R("ra", a(f"R{h}97.2"), 49.9); m.R("rb", b(f"R{h}96.2"), 49.9)
    for q in (a(f"C{h}96.1"), b(f"C{h}95.1")):
        m.RL(q, ("c", q), .03, .6e-9); m.C(("c", q), 0, 100e-9)
    if damper:
        m.RL(a(f"R{h}98.1"), "rc", 49.9, 3.5e-9); m.C("rc", 0, 100e-9)
    m.R(b(f"R{h}94.1"), "vd", 1e3); m.R("vd", 0, 12.1e3); m.C("vcm", 0, 100e-9); m.R("vcm", 0, 50)
    amp(m, "r1", "vcm", "ra0", "ra0", k); m.R("ra0", "rb", 1e-2); amp(m, "r2", "vd", "ra", "ra", k)
    for q in range(3, 11):
        t = f"U{h}{q:02d}"; ma, oa, mb, ob, vp, vn = [(t, x) for x in ("ma", "oa", "mb", "ob", "vp", "vn")]
        m.R(ma, 0, 12.1e3); m.C(ma, 0, 1.5e-12); m.R(ma, oa, 1e3); m.RL(oa, (t, "cf"), .1, 6e-9); m.C((t, "cf"), ma, 22e-12); amp(m, t + "a", a(t + ".3"), ma, oa, k); m.C(oa, 0, 1.5e-12)
        m.R(oa, mb, 1e3); m.R(mb, ob, 1e3); m.C(mb, 0, .6e-12); amp(m, t + "b", b(t + ".5"), mb, ob, k); m.C(ob, 0, .4e-12)
        m.R(ob, vp, 49.9); m.R(oa, vn, 49.9); m.C(vp, vn, 153e-12); m.C(vp, 0, 20e-12); m.C(vn, 0, 20e-12)
    return m


def job(x):
    T, h, i, damper = x; return half(T, h, dict(BASE, **SETS[i][1]), damper).worst()


def run():
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    T = json.loads(subprocess.run(["/usr/bin/python3", __file__, "board"], capture_output=True, text=True, check=True).stdout.splitlines()[-1])
    has = all(f"R{h}98.1" in T[f"Net-(U{h}03A-+)"]["P"] for h in "45"); J = [(T, h, i, d) for d in (True, False) if has or not d for i in range(len(SETS)) for h in "45"]
    sys.path.insert(0, str(Path(__file__).parent)); import afe_scope_ref                              # run.py loads this file without a name the processes could find
    with Pool(min(6, os.cpu_count())) as p:
        R = dict(zip([(d, i, h) for _, h, i, d in J], p.map(afe_scope_ref.job, J, 1)))
    show = lambda d, i: " / ".join(f"{R[d, i, h][0]:+.3f}".replace(".", ",").replace("-", "−") + f" на {R[d, i, h][1] / 1e6:.0f} МГц" for h in "45"); rows = []
    for i, (name, _) in enumerate(SETS):
        if has:
            rows.append((f"С R#98 и C#98: {name}", show(True, i), ""))
    rows += [(f"Без них: {name}", show(False, i), "раскачивается" if min(R[False, i, h][0] for h in "45") < 0 else "на грани" if min(R[False, i, h][0] for h in "45") < .01 else "") for i, (name, _) in enumerate(SETS)]
    low = min(R[has, i, h][0] for i in range(len(SETS)) for h in "45")
    return {"name": "Осциллограф AFE: опорные линии не раскачиваются", "passed": low > .01, "limit": "затухание самого слабого колебания больше 0,01 при всех наборах; два числа — половины A и B карты", "rows": rows}


if __name__ == "__main__":
    read_board() if sys.argv[1:] == ["board"] else print(json.dumps(run(), ensure_ascii=False, indent=1))
