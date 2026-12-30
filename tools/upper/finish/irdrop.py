#!/usr/bin/env python3
"""irdrop.py BOARD ["rail,rail"] : DC drop of the supply rails, for the slot rails from the card-edge contacts, over the real copper (tracks, arcs, vias, filled zones on a 0.25 mm grid).
Copper: outer 35 um, inner 17.5 um, 20 C -> x1.2 for a warm board. Ferrites are joined by their DC resistance.
Loads are worst case from the data sheets where known; ASSUMED ones are marked. Needs numpy + scipy."""
import sys, math, collections, pcbnew, numpy as np
from scipy.sparse import coo_matrix; from scipy.sparse.linalg import spsolve
mm = pcbnew.ToMM; b = pcbnew.LoadBoard(sys.argv[1]); RHO = 1.72e-5 * 1.2     # ohm*mm, warm
CU = list(b.GetEnabledLayers().CuStack()); TH = {l: .035 if l in (pcbnew.F_Cu, pcbnew.B_Cu) else .0175 for l in CU}; G = 0.25
pads = collections.defaultdict(list)
for f in b.GetFootprints():
    for p in f.Pads(): pads[p.GetNetname()].append((f.GetReference(), p))
def split(refs, n, i):
    k = [r + '.' + q for r, q in refs]; return {x: i / len(k) for x in k}
def net_of(ref, num): return next(p.GetNetname() for f in [b.FindFootprintByReference(ref)] for p in f.Pads() if p.GetNumber() == num)
AV = '1 4 7 8 11 12 37 42 45 48 51 59 62'.split(); DV = '14 35'.split()
RAILS = {
 '+1V8': dict(v=1.8, src='L102.2', nets=['+1V8', net_of('U401', '1'), net_of('U401', '14'), net_of('U501', '1'), net_of('U501', '14')],
   links=[('FB401', .15), ('FB402', .15), ('FB501', .15), ('FB502', .15)],
   load={**{u + '.' + p: .234 / 13 for u in ('U401', 'U501') for p in AV}, **{u + '.' + p: .085 / 2 for u in ('U401', 'U501') for p in DV}}, lo=1.7, note='AD9637-80 max'),
 '+1V1': dict(v=1.1, src='L101.2', nets=['+1V1'], links=[], load={'U201.' + p: .5 / 6 for p in 'G6 G7 G9 L8 L9 L10'.split()}, lo=1.045, note='ASSUMED 0.5 A core'),
 '+2V5': dict(v=2.5, src='U103.5', nets=['+2V5', net_of('U201', 'G11')], links=[('FB201', .15)], load={**{'U201.' + p: .1 / 4 for p in 'J6 J7 K11 L11'.split()}, 'U201.G11': .02, 'U201.L7': .02}, lo=2.375, note='ASSUMED 0.1 A IO + 40 mA AUX'),
}
DRV = [f.GetReference() for f in b.GetFootprints() if any(p.GetNumber() == '8' and p.GetNetname() == '+2V8' for p in f.Pads())]
RAILS['+2V8'] = dict(v=2.8, src='U104.5', nets=['+2V8'], links=[], load={r + '.8': .015 for r in DRV}, lo=2.6, note='ASSUMED 15 mA per driver x %d' % len(DRV))
RAILS['+3V3'] = dict(v=3.3, src='FB104.2', nets=['+3V3'], links=[], load={**{'U201.' + p: .3 / 9 for p in 'F6 F7 F10 F11 H11 J11 H6 H7 L6'.split()}, **{'U%d.16' % (220 + i): .005 for i in range(16)}, 'U202.8': .03, 'U301.4': .01, 'U302.4': .01}, lo=3.135, note='ASSUMED 0.3 A FPGA IO + logic')

def contacts(nums): return [('J101.%d' % n, .02) for n in nums]     # one card-edge contact about 20 mohm
OPA = [f.GetReference() for f in b.GetFootprints() if f.GetValue().startswith('OPA197')]; DAC = [f.GetReference() for f in b.GetFootprints() if f.GetValue() == 'MS9714']
N = lambda ref, num: net_of(ref, num)
RAILS['+5V'] = dict(v=5.0, src='SLOT', feed=contacts([128, 129, 130, 272, 273, 274]), nets=[N('FB103', '1'), '+5V', N('U301', '1'), N('U302', '1')], links=[('FB103', .05), ('FB301', .05), ('FB302', .05)],
   load={'U105.3': .24, 'U101.4': .13, 'U102.4': .26, **{u + '.' + p: .0435 / 4 for u in ('U301', 'U302') for p in '1 37 38 48'.split()}}, lo=4.75, note='DAC 240 mA, 1V1 130, 1V8 260, 2 x AD7606B 43.5')
RAILS['+3V3 slot'] = dict(v=3.3, src='SLOT', feed=contacts([132, 133, 134, 276, 277, 278]), nets=[N('FB104', '1'), '+3V3'], links=[('FB104', .05)],
   load={'U103.1': .14, 'U104.1': .27, **{'U201.' + p: .3 / 9 for p in 'F6 F7 F10 F11 H11 J11 H6 H7 L6'.split()}, **{'U%d.16' % (220 + i): .001 for i in range(16)}, 'U202.8': .03, 'U301.23': .01, 'U302.23': .01, 'Y201.4': .01}, lo=3.135, note='2V5 140, 2V8 270, FPGA IO 300 mA assumed')
RAILS['+18V'] = dict(v=18, src='SLOT', feed=contacts([122, 123, 266, 267]), nets=[N('FB101', '1'), N('FB101', '2')], links=[('FB101', .05)], load={'U106.3': .18}, lo=17.2, note='64 op amps 1.3 mA + 16 x 5 mA')
RAILS['-18V'] = dict(v=18, src='SLOT', feed=contacts([125, 126, 269, 270]), nets=[N('FB102', '1'), N('FB102', '2')], links=[('FB102', .05)], load={'U107.2': .18}, lo=17.2, note='64 op amps 1.3 mA + 16 x 5 mA')
RAILS['+15V'] = dict(v=15, src='U106.2', nets=[N('U106', '2'), '+15V'], links=[('R123', .22)], load={r + '.5': .18 / 64 for r in OPA}, lo=14.8, note='64 op amps 1.3 mA + 16 x 5 mA; 0.22 ohm R123')
RAILS['-15V'] = dict(v=15, src='U107.3', nets=[N('U107', '3'), '-15V'], links=[('R133', .22)], load={r + '.2': .18 / 64 for r in OPA}, lo=14.8, note='64 op amps 1.3 mA + 16 x 5 mA; 0.22 ohm R133')
RAILS['+3.3VA'] = dict(v=3.3, src='U105.2', nets=['+3.3VA'], links=[], load={r + '.' + p: .0075 for r in DAC for p in ('24', '27')}, lo=3.1, note='16 x MS9714 15 mA')
def points(t):
    s, e = t.GetStart(), t.GetEnd(); P = lambda v: (mm(v.x), mm(v.y))
    return P(s), P(e)
def solve(name, R):
    idx = {}; ed = []
    def node(k): return idx.setdefault(k, len(idx))
    def add(a, c, r, info=None): ed.append((node(a), node(c), 1 / max(r, 1e-6), info))
    maxi = {}
    for net in R['nets']:
        T = [t for t in b.GetTracks() if t.GetNetname() == net]; pts = collections.defaultdict(list)   # layer -> contact points
        vias = [t for t in T if t.Type() == pcbnew.PCB_VIA_T]; seg = [t for t in T if t.Type() != pcbnew.PCB_VIA_T]
        for v in vias:
            q = (mm(v.GetX()), mm(v.GetY())); ls = [l for l in CU if v.IsOnLayer(l)]; micro = v.GetViaType() == pcbnew.VIATYPE_MICROVIA
            for l in ls: pts[l].append((('v', v.m_Uuid.AsString(), l), q, mm(v.GetWidth(l)) / 2))
            for l, m in zip(ls, ls[1:]): add(('v', v.m_Uuid.AsString(), l), ('v', v.m_Uuid.AsString(), m), .0012 if micro else .0003)
        for ref, p in pads[net]:
            for l in CU:
                if p.IsOnLayer(l): pts[l].append((('p', ref + '.' + p.GetNumber()), p, None))
            node(('p', ref + '.' + p.GetNumber()))
        for l in CU:                                          # a via in (or touching) a pad, pads that overlap
            P_ = [x for x in pts[l] if x[2] is None]
            for k, q, rad in pts[l]:
                if rad is None: continue
                for k2, p, _ in P_:
                    if p.HitTest(pcbnew.VECTOR2I(pcbnew.FromMM(q[0]), pcbnew.FromMM(q[1])), pcbnew.FromMM(rad * .8)): add(k, k2, 1e-4)
        for z in b.Zones():
            if z.GetNetname() != net or z.IsTeardropArea(): continue
            for l in z.GetLayerSet().Seq():
                fp = z.GetFilledPolysList(l); bb = fp.BBox(); x0, y0 = mm(bb.GetLeft()), mm(bb.GetTop()); nx, ny = int(mm(bb.GetWidth()) / G) + 2, int(mm(bb.GetHeight()) / G) + 2
                r = RHO / TH[l]; ins = {}
                for i in range(nx):
                    for j in range(ny):
                        if fp.Contains(pcbnew.VECTOR2I(pcbnew.FromMM(x0 + i * G), pcbnew.FromMM(y0 + j * G))): ins[(i, j)] = 1
                for i, j in ins:
                    for d in ((1, 0), (0, 1)):
                        if (i + d[0], j + d[1]) in ins: add(('z', net, l, z.m_Uuid.AsString(), i, j), ('z', net, l, z.m_Uuid.AsString(), i + d[0], j + d[1]), r)
                for k, q, rad in list(pts[l]):
                    if rad is None:                       # a pad: every zone node under it
                        bp = q.GetBoundingBox(); bx0, bx1, by0, by1 = mm(bp.GetLeft()), mm(bp.GetRight()), mm(bp.GetTop()), mm(bp.GetBottom())
                        near = [(i, j) for i in range(int((bx0 - x0) / G) - 1, int((bx1 - x0) / G) + 3) for j in range(int((by0 - y0) / G) - 1, int((by1 - y0) / G) + 3)
                                if (i, j) in ins and q.HitTest(pcbnew.VECTOR2I(pcbnew.FromMM(x0 + i * G), pcbnew.FromMM(y0 + j * G)), pcbnew.FromMM(G * .6))]
                    else:
                        c, rr = q, max(rad, .2) + G
                        near = [(i, j) for i in range(int((c[0] - rr - x0) / G), int((c[0] + rr - x0) / G) + 2) for j in range(int((c[1] - rr - y0) / G), int((c[1] + rr - y0) / G) + 2) if (i, j) in ins and math.dist(c, (x0 + i * G, y0 + j * G)) <= rr]
                    for i, j in near: add(k, ('z', net, l, z.m_Uuid.AsString(), i, j), r * .5 * len(near) ** .5)
        # tracks cut at every contact
        for t in seg:
            a, e = points(t); l = t.GetLayer(); L = mm(t.GetLength()); w = mm(t.GetWidth()); cut = [(0, ('t', l, net, round(a[0], 2), round(a[1], 2))), (1, ('t', l, net, round(e[0], 2), round(e[1], 2)))]
            D = math.dist(a, e)
            def on(q):
                if D < 1e-6: return None
                s = max(0, min(1, ((q[0] - a[0]) * (e[0] - a[0]) + (q[1] - a[1]) * (e[1] - a[1])) / D / D)); return s, math.dist(q, (a[0] + s * (e[0] - a[0]), a[1] + s * (e[1] - a[1])))
            for k, q, rad in pts[l]:
                if rad is not None:
                    h = on(q)
                    if h and h[1] < rad: cut.append((h[0], k))
                else:
                    for s, v in ((0, t.GetStart()), (1, t.GetEnd())):
                        if q.HitTest(v): cut.append((s, k))
            if t.Type() == pcbnew.PCB_TRACE_T:
                for o in seg:
                    if o is not t and o.GetLayer() == l:
                        for q in points(o):
                            h = on(q)
                            if h and h[1] < w / 2: cut.append((h[0], ('t', l, net, round(q[0], 2), round(q[1], 2))))
            cut.sort(key=lambda c: c[0])
            for (s, k), (s2, k2) in zip(cut, cut[1:]):
                if k != k2: add(k, k2, RHO * (s2 - s) * L / w / TH[l], (net, l, w, (round((a[0] + e[0]) / 2, 1), round((a[1] + e[1]) / 2, 1))))
    for ref, r in R['links']: add(('p', ref + '.1'), ('p', ref + '.2'), r)
    for k, r in R.get('feed', []): add(('p', 'SLOT'), ('p', k), r)
    n = len(idx); src = idx[('p', R['src'])]; I = np.zeros(n)
    R['load'] = {k: i for k, i in R['load'].items() if ('p', k) in idx}
    for k, i in R['load'].items(): I[idx[('p', k)]] -= i
    a = np.array([e[0] for e in ed]); c = np.array([e[1] for e in ed]); g = np.array([e[2] for e in ed])
    A = coo_matrix((np.r_[g, g, -g, -g, [1e6], np.full(n, 1e-9)], (np.r_[a, c, a, c, [src], np.arange(n)], np.r_[a, c, c, a, [src], np.arange(n)])), shape=(n, n)).tocsr()
    v = spsolve(A, I); inv = {k: v[i] for k, i in idx.items()}; drop = {k: -inv[('p', k)] * 1000 for k in R['load']}
    w = sorted(drop.items(), key=lambda q: -q[1]); bad = [k for k, d in w if R['v'] - d / 1000 < R['lo']]
    print('%s total %.2f A (%s): worst %s %.0f mV -> %.3f V (min %.3f V) %s' % (name, sum(R['load'].values()), R['note'], w[0][0], w[0][1], R['v'] - w[0][1] / 1000, R['lo'], 'FAIL %d pins' % len(bad) if bad else 'ok'))
    print('   ', ' '.join('%s %.0f' % q for q in w))
    hot = 0                                                   # warmest track: heat goes through 0.1 mm of FR-4 (0.3 W/mK) into the next plane
    for x, y, gg, info in ed:
        if info:
            i = abs(v[x] - v[y]) * gg; nn, l, tw, at = info; k = i * i * RHO / tw / TH[l] * 1000 * .1 / .3 / (tw + .2)
            if k > hot: hot, where = k, '%.2f A in %.2f mm, %s at %s' % (i, tw, b.GetLayerName(l), at)
    if hot: print('    warmest track +%.1f C over the plane: %s' % (hot, where))
for n, R in RAILS.items():
    if len(sys.argv) < 3 or n in sys.argv[2].split(','): solve(n, R)
