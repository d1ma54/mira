"""geo.py : the board as shapes in a grid and free(): does a course of given width fit (30.12.2026). For square.py and round.py: exec(open(geo.py)) after b is loaded."""
import sys, math, collections, pcbnew
VT, AT = pcbnew.PCB_VIA_T, pcbnew.PCB_ARC_T; P = lambda v: (v.x / 1e6, v.y / 1e6); V = lambda q: pcbnew.VECTOR2I(round(q[0] * 1e6), round(q[1] * 1e6)); KEEP = []
LI = [b.GetLayerID(l) for l in ('F.Cu', 'In1.Cu', 'In4.Cu', 'In6.Cu', 'B.Cu')]
CLS = {str(k): str(v.GetNetClassName()) for k, v in b.GetNetInfo().NetsByName().items()}
bb = lambda o: (lambda q: (q.GetLeft() / 1e6, q.GetTop() / 1e6, q.GetRight() / 1e6, q.GetBottom() / 1e6))(o.GetBoundingBox())
f2 = b.FindFootprintByReference('U201'); u2 = f2.GetCourtyard(pcbnew.F_CrtYd).BBox(); UB = (u2.GetLeft() / 1e6, u2.GetTop() / 1e6, u2.GetRight() / 1e6, u2.GetBottom() / 1e6); inU = lambda q: q[2] > UB[0] and q[0] < UB[2] and q[3] > UB[1] and q[1] < UB[3]
IT = {}; G = collections.defaultdict(set)
def cells(q): return [(i, j) for i in range(int(q[0]), int(q[2]) + 1) for j in range(int(q[1]), int(q[3]) + 1)]
def reg(o):
    q = bb(o)
    for l in LI:
        if o.IsOnLayer(l):
            k = (id(o), l); IT[k] = (o.GetEffectiveShape(l), l, o.GetNetname(), q, 'v' if o.Type() == VT else 'p' if o.Type() == pcbnew.PCB_PAD_T else 't', o); [G[c].add(k) for c in cells(q)]
def unreg(o):
    for l in LI:
        k = (id(o), l)
        if k in IT: [G[c].discard(k) for c in cells(IT[k][3])]; del IT[k]
ALL = list(b.GetTracks()); PD = list(b.GetPads()); [reg(o) for o in ALL + PD]
ZN = [(z, l) for z in b.Zones() if not z.IsTeardropArea() and not z.GetIsRuleArea() and z.GetNetname() != 'GND' for l in LI if z.IsOnLayer(l)]
def need(n, k):
    c, d = CLS.get(n, ''), CLS.get(k[2], ''); return .5 if ('LowCurrent' in c) != ('LowCurrent' in d) and k[4] != 'p' else .28 if 'DAC_Bus' in c + d and k[4] == 't' else .2
def free(net, l, pts, w, me):
    q = (min(p[0] for p in pts) - w / 2, min(p[1] for p in pts) - w / 2, max(p[0] for p in pts) + w / 2, max(p[1] for p in pts) + w / 2); u = inU(q)
    ks = {k for c in cells((q[0] - .6, q[1] - .6, q[2] + .6, q[3] + .6)) for k in G[c]}
    for k in ks:
        z = IT[k]
        if z[1] != l or z[2] == net or id(z[5]) in me: continue
        n = (.155 if z[4] == 'v' else .1) if u and inU(z[3]) else need(net, z)
        for a, c in zip(pts, pts[1:]):
            if z[0].Collide(pcbnew.SEG(V(a), V(c)), round((n + w / 2) * 1e6) - 500): return False
    for z, m in ZN:
        if m == l and z.GetNetname() != net and any(z.Outline().Collide(pcbnew.SEG(V(a), V(c)), round(w / 2 * 1e6)) for a, c in zip(pts, pts[1:])): return False
    return True
